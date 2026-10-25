#include <fmt/format.h>
#include <csignal>
#include <string>
#include "AIconLabel.hpp"
#include "util/command_line_stream.hpp"
#include <memory>
#include "util/command.hpp"
#include "util/json.hpp"
#include "util/sleeper_thread.hpp"

// Exercise the real parser without starting a bar or a command worker.
#define private public
#include "modules/custom.hpp"
#undef private
#include <cassert>
#include <gtkmm/main.h>

std::mutex reap_mtx;
std::list<pid_t> reap;

class MenuFixture : public waybar::modules::Custom {
 public:
  explicit MenuFixture(const Json::Value& config) : Custom("fixture", "", config, "") {}
  GtkMenuItem* item(const std::string& id) { return submenus_.at(id); }
  const auto& actions() { return menuActionsMap_; }
};

int main(int argc, char** argv) {
  Gtk::Main gtk(argc, argv);
  assert(argc == 2);
  Json::Value config;
  config["menu"] = "on-click-right";
  config["menu-file"] = argv[1];
  config["menu-actions"]["favorite"] = "true";
  config["menu-actions"]["shuffle"] = "true";
  config["menu-actions"]["repeat"] = "true";
  MenuFixture fixture(config);
  auto favorite = fixture.item("favorite");
  const auto actions = fixture.actions();
  fixture.output_ = {0, R"({"menu-labels":{"favorite":"♥ Favorite","shuffle":"Shuffle: On","repeat":"Repeat: 1","unknown":"ignored"}})"};
  fixture.parseOutputJson();
  assert(std::string(gtk_menu_item_get_label(favorite)) == "♥ Favorite");
  assert(std::string(gtk_menu_item_get_label(fixture.item("shuffle"))) == "Shuffle: On");
  assert(std::string(gtk_menu_item_get_label(fixture.item("repeat"))) == "Repeat: 1");
  fixture.output_ = {0, R"({"menu-labels":{"favorite":false,"repeat":4}})"};
  fixture.parseOutputJson();
  assert(std::string(gtk_menu_item_get_label(favorite)) == "♥ Favorite");
  fixture.output_ = {0, R"({"menu-labels":{"favorite":"♡ Favorite","shuffle":"Shuffle: Off","repeat":"Repeat: All"}})"};
  fixture.parseOutputJson();
  assert(fixture.item("favorite") == favorite);
  assert(std::string(gtk_menu_item_get_label(favorite)) == "♡ Favorite");
  assert(fixture.actions() == actions);
  g_print("GTK menu labels update in place; invalid values are ignored and actions are preserved.\n");
}
