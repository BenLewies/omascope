#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/pointer/PointerManager.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/managers/SessionLockManager.hpp>
#include <chrono>
#include <deque>
#include <sstream>
#include <stdexcept>

static CHyprSignalListener buttonListener;
static SP<SHyprCtlCommand> command;
static HANDLE handle;
static uint64_t serial = 0;
static auto lastPoll = std::chrono::steady_clock::time_point{};
struct Click { uint64_t id; double x,y; uint32_t button, time; };
static std::deque<Click> clicks;
static bool visible() {
    return g_pHyprRenderer && Pointer::mgr() && g_pSessionLockManager &&
        !g_pSessionLockManager->isSessionLocked() && g_pHyprRenderer->shouldRenderCursor();
}
APICALL EXPORT std::string PLUGIN_API_VERSION() { return HYPRLAND_API_VERSION; }
APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE h) {
    handle=h;
    if (HyprlandAPI::getHyprlandVersion(h).hash != GIT_COMMIT_HASH)
        throw std::runtime_error("Recording pointer bridge needs rebuilding for this Hyprland version");
    command=HyprlandAPI::registerHyprCtlCommand(h, {"omascope-pointer",true,[](eHyprCtlOutputFormat,std::string){
        lastPoll=std::chrono::steady_clock::now();
        const auto p=Pointer::mgr()->position();
        std::ostringstream out;
        out << "{\"x\":" << p.x << ",\"y\":" << p.y << ",\"visible\":" << (visible()?"true":"false") << ",\"clicks\":[";
        bool first=true;
        for (auto& c: clicks) {
            if(!first) out << ','; first=false;
            out << "{\"id\":" << c.id << ",\"x\":" << c.x << ",\"y\":" << c.y << ",\"button\":" << c.button << ",\"time\":" << c.time << '}';
        }
        clicks.clear();
        out << "]}"; return out.str();
    }});
    buttonListener=Event::bus()->m_events.input.mouse.button.listen([](const IPointer::SButtonEvent& e, Event::SCallbackInfo&){
        if (e.state != WL_POINTER_BUTTON_STATE_PRESSED || (e.button!=272 && e.button!=273) || !visible() ||
            std::chrono::steady_clock::now()-lastPoll > std::chrono::seconds(1)) return;
        const auto p=Pointer::mgr()->position();
        if(clicks.size()==32) clicks.pop_front();
        clicks.push_back({++serial,p.x,p.y,e.button,e.timeMs});
    });
    return {"omascope-pointer","Read-only cursor visibility and click bridge","Local customization","1.0"};
}
APICALL EXPORT void PLUGIN_EXIT() {
    buttonListener.reset();
    if(command) HyprlandAPI::unregisterHyprCtlCommand(handle,command);
    command.reset();clicks.clear();
}
