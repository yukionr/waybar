#include WAYBAR_SOURCE_MAIN

#include <spdlog/sinks/ostream_sink.h>
#include <fcntl.h>

#include <cassert>
#include <sstream>

#include "modules/wayfire/backend.hpp"

namespace waybar::modules::wayfire {
void pack_and_write(Sock& sock, std::string&& buf);
}

static int intercepted_fd = -1;
static int calls = 0;
static int failure = 0;
static std::string output;

extern "C" ssize_t __real_write(int, const void*, size_t);
extern "C" ssize_t __wrap_write(int fd, const void* buffer, size_t count) {
  if (fd != intercepted_fd) return __real_write(fd, buffer, count);
  ++calls;
  if (calls == 1) {
    errno = EINTR;
    return -1;
  }
  if (failure) {
    errno = EIO;
    return failure == 1 ? 0 : -1;
  }
  size_t size = std::min(count, size_t{2});
  output.append(static_cast<const char*>(buffer), size);
  return size;
}

static void check_journal() {
  std::ostringstream messages;
  auto sink = std::make_shared<spdlog::sinks::ostream_sink_mt>(messages);
  auto logger = std::make_shared<spdlog::logger>("warning-test", sink);
  spdlog::set_default_logger(logger);
  logger->set_level(spdlog::level::info);
  for (const char* value : {"0:0junk", "", "0", "0/0", ":1", "1:", "-1:0",
                            "0:184467440737095516160", "184467440737095516160:0",
                            "0:0:0"}) {
    messages.str("");
    setenv("JOURNAL_STREAM", value, 1);
    logToJournalIfRunAsService();
    assert(spdlog::default_logger() == logger);
    assert(messages.str().find("malformed JOURNAL_STREAM") != std::string::npos);
    assert(messages.str().find("does not point to stderr") == std::string::npos);
  }
  messages.str("");
  setenv("JOURNAL_STREAM", "0:0", 1);
  logToJournalIfRunAsService();
  assert(spdlog::default_logger() == logger);
  assert(messages.str().find("does not point to stderr") != std::string::npos);
  struct stat status{};
  assert(fstat(STDERR_FILENO, &status) == 0);
  auto stream = std::to_string(status.st_dev) + ":" + std::to_string(status.st_ino);
  setenv("JOURNAL_STREAM", stream.c_str(), 1);
  logToJournalIfRunAsService();
  assert(spdlog::default_logger()->name() == "native_journal");
  spdlog::set_default_logger(logger);
  spdlog::drop("native_journal");
  unsetenv("JOURNAL_STREAM");
}

static void check_wayfire() {
  using namespace waybar::modules::wayfire;
  Sock fd{open("/dev/null", O_WRONLY | O_CLOEXEC)};
  assert(fd.get() >= 0);
  intercepted_fd = fd.get();
  for (const auto& payload : {std::string("a\0bcd", 5), std::string()}) {
    calls = 0;
    output.clear();
    pack_and_write(fd, std::string(payload));
    auto expected = std::string(4, '\0');
    expected[0] = static_cast<char>(payload.size());
    expected += payload;
    assert(output == expected);
  }
  for (failure = 1; failure <= 2; ++failure) {
    calls = 0;
    bool threw = false;
    try {
      pack_and_write(fd, "hello");
    } catch (const std::runtime_error&) {
      threw = true;
    }
    assert(threw);
    assert(calls == 2);
  }
  intercepted_fd = -1;
}

int main(int argc, char** argv) {
  assert(argc == 2);
  if (std::string(argv[1]) == "journal") check_journal();
  else check_wayfire();
}
