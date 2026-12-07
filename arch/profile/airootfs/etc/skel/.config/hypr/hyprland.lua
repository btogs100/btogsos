-- btogsOS Arch edition: Hyprland (Lua config, Hyprland 0.55+)
-- Keys: Super = the Search key on a Chromebook, the Windows key elsewhere.
--   Super+Space  apps          Super+Enter  terminal      Super+E  files
--   Super+B      browser       Super+Q      close window  Super+F  full screen
--   Super+V      float/tile    Super+1..9   workspaces    Super+/  all shortcuts
--   Super+L      lock          Super+Shift+S  screenshot of an area
-- Wiki: https://wiki.hypr.land/configuring/

hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

local terminal = "foot"
local files    = "thunar"
local browser  = "firefox"
local menu     = "fuzzel"

-- autostart: bar, wallpaper, notifications, tray, welcome on the live USB
hl.on("hyprland.start", function()
    hl.exec_cmd("btogsos-session")
end)

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("GDK_BACKEND", "wayland,x11")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")

-- keyboard layout chosen in the installer (/etc/btogsos/hypr-keyboard.lua)
local ok, kb = pcall(dofile, "/etc/btogsos/hypr-keyboard.lua")
if not ok or type(kb) ~= "table" then kb = { layout = "us", variant = "" } end

hl.config({
    general = {
        gaps_in = 4,
        gaps_out = 8,
        border_size = 2,
        -- orange → cyan, the btogsOS colours
        col = {
            active_border   = { colors = { "rgba(ff7a1aff)", "rgba(2ec4d6ff)" }, angle = 45 },
            inactive_border = "rgba(3a3c41cc)",
        },
        resize_on_border = true,
        layout = "dwindle",
    },
    decoration = {
        rounding = 8,
        active_opacity = 1.0,
        inactive_opacity = 0.97,
        shadow = { enabled = true, range = 14, render_power = 3, color = 0x66000000 },
        -- Blur costs the most GPU time; off keeps a Chromebook snappy. Set to true if you like.
        blur = { enabled = false, size = 6, passes = 2 },
    },
    animations = { enabled = true },
    dwindle = { preserve_split = true },
    input = {
        kb_layout = kb.layout or "us",
        kb_variant = kb.variant or "",
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = { natural_scroll = true, tap_to_click = true, disable_while_typing = true },
    },
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        force_default_wallpaper = 0,
        background_color = 0xff1e1f22,
    },
})

-- short, springy animations: quick even on a 2-core Celeron
hl.curve("snap", { type = "bezier", points = { {0.2, 0.9}, {0.1, 1.0} } })
hl.animation({ leaf = "global",     enabled = true, speed = 4, bezier = "snap" })
hl.animation({ leaf = "windowsIn",  enabled = true, speed = 3, bezier = "snap", style = "popin 88%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 3, bezier = "snap", style = "popin 88%" })
hl.animation({ leaf = "fade",       enabled = true, speed = 3, bezier = "snap" })
hl.animation({ leaf = "border",     enabled = true, speed = 4, bezier = "snap" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 3, bezier = "snap", style = "slide" })

-- windows that are nicer floating
hl.window_rule({
    name  = "btogsos-float-dialogs",
    match = { class = "^(org.pulseaudio.pavucontrol|pavucontrol|blueman-manager|nm-connection-editor|org.gnome.Calculator|zenity)$" },
    float = true,
    center = true,
})
hl.window_rule({
    name  = "btogsos-installer",
    match = { class = "^(calamares|io.calamares.calamares)$" },
    float = true,
    center = true,
    size  = "980 680",
})

-- keys
local mod = "SUPER"
hl.bind(mod .. " + Return", hl.dsp.exec_cmd(terminal))
hl.bind(mod .. " + Space",  hl.dsp.exec_cmd(menu))
hl.bind(mod .. " + D",      hl.dsp.exec_cmd(menu))
hl.bind(mod .. " + E",      hl.dsp.exec_cmd(files))
hl.bind(mod .. " + B",      hl.dsp.exec_cmd(browser))
hl.bind(mod .. " + Q",      hl.dsp.window.close())
hl.bind(mod .. " + F",      hl.dsp.window.fullscreen())
hl.bind(mod .. " + V",      hl.dsp.window.float({ action = "toggle" }))
hl.bind(mod .. " + P",      hl.dsp.window.pseudo())
hl.bind(mod .. " + J",      hl.dsp.layout("togglesplit"))
hl.bind(mod .. " + L",      hl.dsp.exec_cmd("loginctl lock-session; pidof hyprlock || hyprlock"))
hl.bind(mod .. " + slash",  hl.dsp.exec_cmd("btogsos-keys"))
hl.bind(mod .. " + Escape", hl.dsp.exec_cmd("btogsos-power"))
hl.bind(mod .. " + SHIFT + S", hl.dsp.exec_cmd("btogsos-screenshot area"))
hl.bind("Print",            hl.dsp.exec_cmd("btogsos-screenshot full"))
hl.bind("ALT + Tab",        hl.dsp.window.cycle_next())

for _, d in ipairs({ "left", "right", "up", "down" }) do
    hl.bind(mod .. " + " .. d,             hl.dsp.focus({ direction = d }))
    hl.bind(mod .. " + SHIFT + " .. d,     hl.dsp.window.move({ direction = d }))
end
for i = 1, 9 do
    hl.bind(mod .. " + " .. i,             hl.dsp.focus({ workspace = i }))
    hl.bind(mod .. " + SHIFT + " .. i,     hl.dsp.window.move({ workspace = i }))
end
hl.bind(mod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))
hl.bind(mod .. " + mouse:272",  hl.dsp.window.drag(),   { mouse = true })
hl.bind(mod .. " + mouse:273",  hl.dsp.window.resize(), { mouse = true })

-- media and brightness keys (a Chromebook's top row sends these too)
hl.bind("XF86AudioRaiseVolume",  hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume",  hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",         hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),     { locked = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%+"),                  { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%-"),                  { locked = true, repeating = true })
hl.bind("XF86AudioPlay",         hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",         hl.dsp.exec_cmd("playerctl next"),       { locked = true })
hl.bind("XF86AudioPrev",         hl.dsp.exec_cmd("playerctl previous"),   { locked = true })

-- Your own additions go below (this file is yours; the original is in /etc/skel).
