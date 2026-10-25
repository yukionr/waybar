#include "modules/hyprland/backend.hpp"
#include <cassert>
#include <iostream>
class IPC : public waybar::modules::hyprland::IPC {
 public:
  using waybar::modules::hyprland::IPC::isLuaConfigProvider;
};

int main(int argc, char** argv) {
  if (argc == 3) {
    std::cout << IPC::dispatch(argv[1], argv[2]);
    return 0;
  }
  assert(IPC::isLuaConfigProvider("configProvider: lua\n"));
  assert(IPC::isLuaConfigProvider("other: value\nconfigProvider:\t lua \t\n"));
  assert(!IPC::isLuaConfigProvider("configProvider: hyprlang\n"));
  assert(!IPC::isLuaConfigProvider("configProvider: lua-other\n"));
  assert(!IPC::isLuaConfigProvider("older compositor output\n"));
  assert(IPC::buildLuaDispatch("workspace", "2") ==
         "/dispatch hl.dsp.focus({ workspace = \"2\" })");
  assert(IPC::buildLuaDispatch("focusworkspaceoncurrentmonitor", "name:editor") ==
         "/dispatch hl.dsp.focus({ workspace = \"name:editor\", on_current_monitor = true })");
  assert(IPC::buildLuaDispatch("togglespecialworkspace", "scratch") ==
         "/dispatch hl.dsp.workspace.toggle_special(\"scratch\")");
  assert(IPC::buildLuaDispatch("togglespecialworkspace", "") ==
         "/dispatch hl.dsp.workspace.toggle_special()");
  assert(IPC::buildLuaDispatch("workspace", "name:a\"\\\n7") ==
         "/dispatch hl.dsp.focus({ workspace = \"name:a\\\"\\\\\\0107\" })");
  assert(IPC::buildLuaDispatch("workspace", "name:日本語") ==
         "/dispatch hl.dsp.focus({ workspace = \"name:日本語\" })");
  std::cout << "Workspace Lua dispatch and config-provider checks passed.\n";
}
