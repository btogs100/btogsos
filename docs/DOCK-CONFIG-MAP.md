# How BtOS settings map to Plasma

BtOS keeps its own settings in `~/.config/btogsosrc` (INI, btogsOS's own keys, so
nothing pretends to be a Plasma key). Applying them uses only documented Plasma
mechanisms:

- **Plasma desktop scripting** (JavaScript run by plasmashell over D-Bus:
  `org.kde.PlasmaShell.evaluateScript`). See `btosctl print-js`.
- **Generated Plasma theme** in `~/.local/share/plasma/desktoptheme/btogsos-user-{a,b}`
  (panel corners, translucency, indicator, content margins), switched with
  `plasma-apply-desktoptheme`.
- **kwriteconfig6** for KWin and plasmashell settings, then KWin `reconfigure`.

"Live" means applied immediately when you press Apply; "login" means at next login.
"Verify" marks things to confirm on the real system (see VERIFY.md).

## Dock (`[Dock]`)

| BtOS key | Values | Plasma mechanism | When |
|---|---|---|---|
| `position` | bottom/top/left/right | `panel.location` | live |
| `alignment` | start/center/end | `panel.alignment` = left/center/right | live |
| `floating` | bool | `panel.floating` (checked with `has()`; Plasma ≥ 5.25) | live |
| *gap from edge* | — | not configurable in Plasma 6.3 (shown greyed out) | — |
| `length` | fit/fill/custom | `panel.lengthMode` (Plasma ≥ 6.1, checked) + `minimumLength`/`maximumLength` for custom | live |
| `thickness` | px | `panel.height` | live |
| `icon_size` | px | theme content margins: `padding = (thickness − icon_size)/2` via `hint-*-margin` elements in `widgets/panel-background` | live |
| `icon_spacing` | 0–3 | Task Manager `[General] iconSpacing` (verify) | live |
| `roundness` | sharp/subtle/medium/pill | generated `widgets/panel-background.svg` corner radius 0/8/14/half-thickness | live |
| `opacity` | 0.2–1.0 | fill opacity of the generated theme (`translucent/` variant); `opaque/` variant is always 100 % | live |
| `opacity_mode` | adaptive/translucent/opaque | `plasmashellrc [PlasmaViews][Panel <id>] panelOpacity` = 0/2/1 (verify) | login |
| blur strength / effects off | see Appearance | KWin blur effect | live |
| `hiding` | none/autohide/dodgewindows/windowsgobelow | `panel.hiding` | live |
| `indicator` | dot/line/none | generated `widgets/tasks.svg` (prefixes mirrored from the installed Breeze theme) | live |
| `indicator_color` | duo/accent/neutral | tasks.svg colour classes: **duo** (default) = `ColorScheme-Highlight` (orange) for running apps and `ColorScheme-ButtonFocus` (the scheme's focus colour, cyan) for the active one, plus a cyan hover tint; **accent** = orange only; **neutral** = `ColorScheme-Text` | live |
| `task_labels` | bool | `org.kde.plasma.taskmanager` (labels) vs `org.kde.plasma.icontasks` | live |
| `grouping` | bool | Task Manager `[General] groupingStrategy` 1/0 | live |
| `tray` | dock/floating/hidden | system tray + clock at the end of the dock, or in a small floating panel (top-right, `dodgewindows`), or none | live |
| `divider` | bool | `org.btogsos.divider` widget (ships in btogsos-dock) | live |
| `clock_format` | locale/24h/12h | Digital Clock `[Appearance] use24hFormat` 1/2/0 (verify) | live |
| `clock_date` | bool | Digital Clock `[Appearance] showDate` (verify) | live |
| `tray_hidden` | ids | inner tray containment `[General] hiddenItems` (verify) | live |
| `launcher` | bool | launcher widget present or not | live |
| `launcher_icon` | icon name | launcher `[General] icon` | live |
| `launcher_position` | start/center/end | widget order (+ spacers on full-width docks) | live |
| `screens` | primary/all | one dock per screen via `panel.screen` (checked); else primary only | live |
| `magnification` | — | **not supported** by stock Plasma 6 task managers; needs a third-party task manager. Kept off. | — |
| `launchers` | list | Task Manager `[General] launchers` (pinned apps; preserved across presets) | live |

## Start menu (`[StartMenu]`)

| BtOS key | Values | Plasma mechanism | When |
|---|---|---|---|
| `style` | compact/grid/list | `org.kde.plasma.kickoff` (Application Launcher) / `org.kde.plasma.kickerdash` (Application Dashboard) / `org.kde.plasma.kicker` (Application Menu). The widget is replaced | live |
| `favorites` | desktop ids | `[General] favorites` + `favoritesPortedToKAstats=false`, so Plasma imports them once (verify) | first apply |
| `favorites_view` | grid/list | Kickoff `[General] favoritesDisplay` 0/1 | live |
| `apps_view` | list/grid | Kickoff `[General] applicationsDisplay` 1/0 | live |
| `power_buttons` | ids | `[General] systemFavorites` (lock-screen, logout, switch-user, suspend, hibernate, reboot, shutdown) | live |
| `translucent` | bool | popup opacity in the generated theme (`dialogs/background`) | live |
| icon size, grid columns | — | not configurable in Plasma 6.3 (sized from the screen) | — |
| hide search | — | not possible; all three launchers search as you type | — |

## Appearance (`[Appearance]`)

| BtOS key | Values | Mechanism | When |
|---|---|---|---|
| `mode` | dark/light | `plasma-apply-lookandfeel --apply org.btogsos.desktop[.light]` (colours, icons, Aurorae variant), then the dock theme is re-applied | live (some apps need a restart) |
| `window_buttons` | right/left | `kwinrc [org.kde.kdecoration2] ButtonsOnLeft/ButtonsOnRight` = `M`/`IAX` or `XIA`/`M` (letters: M menu, I minimize, A maximize, X close) | live |
| `effects` | on/off | `kwinrc [Plugins] blurEnabled` (+ `contrastEnabled=false` always), dock theme becomes opaque when off | live |
| `blur_strength` | 1–15 | `kwinrc [Effect-blur] BlurStrength` | live |

The stock **System Settings → Window Decorations** page keeps working: it edits the
same `kwinrc` keys. BtOS only writes them when you change the BtOS setting.

## Software (`[Software]`)

| BtOS key | Mechanism | When |
|---|---|---|
| `update_notifier` | `~/.config/autostart/org.kde.discover.notifier.desktop` with `Hidden=true` (off) or removed (on) | login |
| `flathub` | `pkexec /usr/libexec/btogsos/flathub-helper enable|disable` installs `flatpak` + `plasma-discover-backend-flatpak` and adds/removes the Flathub remote | live (restart Discover) |

## Presets

A preset resets `[Dock]` and `[StartMenu]` to the btogsOS defaults, then applies the
preset's overrides. Your pinned apps, start-menu favourites, Appearance and Software
settings are kept. See `PRESETS` in `src/btos/config.py`.

| | btogsOS | Windows-style | macOS-style | Ubuntu-style |
|---|---|---|---|---|
| Position | bottom, centre | bottom, full width | bottom, centre | left, full height |
| Floating | yes | no | yes | no |
| Corners | 8 px | sharp | 14 px | sharp |
| Indicator | orange dot, cyan when active | line (orange, cyan active) | grey dot | orange dot (side), cyan active |
| Launcher | BtOS logo, first | BtOS logo, left | app grid, first | app grid, bottom |
| Start menu | compact | compact | fullscreen grid | fullscreen grid |
| Tray + clock | end of dock | far right | floating corner widget | floating corner widget |
| Translucency | 80 % | 92 % | 70 % | 88 % |
