#include <epoxy/gl.h>
#include <gtkmm.h>
#include "AModule.hpp"
#include "modules/cava/cava_backend.hpp"
#define private public
#include "modules/cava/cavaGLSL.hpp"
#undef private
#include <cassert>
#include <iostream>

std::mutex reap_mtx;
std::list<pid_t> reap;

int main(int argc, char** argv) {
  Gtk::Main gtk(argc, argv);
  assert(argc == 4);
  Json::Value config;
  config["cava_config"] = argv[1];
  config["method"] = "fifo";
  config["source"] = "/dev/zero";
  config["bars"] = 28;
  config["framerate"] = 30;
  config["sleep_timer"] = 0;
  config["bar-bottom-color"] = "rgba(255, 0, 0, 1.0)";
  config["bar-top-color"] = "rgba(0, 0, 255, 0.25)";
  waybar::modules::cava::CavaGLSL module("", config);
  module.audio_raw_update_conn_.disconnect();
  module.silence_conn_.disconnect();
  module.config_changed_conn_.disconnect();
  module.m_data_.number_of_bars = 28;
  module.m_data_.bars_raw.assign(28, 0.75f);
  module.m_data_.previous_bars_raw.assign(28, 0.75f);

  Gtk::Window window;
  Gtk::Fixed layout;
  window.add(layout);
  layout.put(static_cast<Gtk::Widget&>(module), 0, 0);
  window.show_all();
  int result = 1;
  Glib::signal_timeout().connect([&]() {
    module.gl_area_.make_current();
    const auto error = gtk_gl_area_get_error(module.gl_area_.gobj());
    if (error) {
      std::cerr << error->message << '\n';
      Gtk::Main::quit();
      return false;
    }
    assert(module.gl_area_.get_has_alpha());
    assert(module.shaderProgram_ != 0);
    while (glGetError() != GL_NO_ERROR) {}
    gtk_gl_area_attach_buffers(module.gl_area_.gobj());
    GLint framebuffer;
    glGetIntegerv(GL_FRAMEBUFFER_BINDING, &framebuffer);
    assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
    module.onRender({});
    const auto render_error = glGetError();
    if (render_error != GL_NO_ERROR) std::cerr << "render GL error: " << render_error << '\n';
    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glFinish();
    const int scale = module.gl_area_.get_scale_factor();
    assert(scale == std::stoi(argv[3]));
    const int width = module.gl_area_.get_width() * scale;
    const int height = module.gl_area_.get_height() * scale;
    std::vector<unsigned char> pixels(width * height * 4);
    glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE, pixels.data());
    const auto read_error = glGetError();
    if (read_error != GL_NO_ERROR) std::cerr << "read GL error: " << read_error << '\n';
    assert(read_error == GL_NO_ERROR);
    assert(render_error == GL_NO_ERROR);
    auto at = [&](int x, int y, int channel) {
      return pixels[((y * scale) * width + x * scale) * 4 + channel];
    };
    assert(at(4, 5, 0) > at(4, 5, 2) + 100);
    assert(at(4, 42, 2) > at(4, 42, 0) + 20);
    assert(at(4, 5, 3) > at(4, 42, 3));
    assert(at(4, 57, 3) == 0);
    assert(at(11, 5, 3) == 0);
    auto raw = gdk_pixbuf_new_from_data(pixels.data(), GDK_COLORSPACE_RGB, TRUE, 8,
                                       width, height, width * 4, nullptr, nullptr);
    auto flipped = gdk_pixbuf_flip(raw, FALSE);
    GError* save_error = nullptr;
    assert(gdk_pixbuf_save(flipped, argv[2], "png", &save_error, nullptr));
    g_object_unref(flipped);
    g_object_unref(raw);
    std::cout << "CAVA GL colors, alpha, empty area and gaps passed at scale " << scale << ".\n";
    result = 0;
    Gtk::Main::quit();
    return false;
  }, 500);
  Gtk::Main::run(window);
  return result;
}
