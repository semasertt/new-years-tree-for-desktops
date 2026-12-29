# New Year's Tree for Desktops

**English** | [Türkçe](README.tr.md)

[![Release](https://img.shields.io/github/v/release/semasertt/new-years-tree-for-desktops)](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/semasertt/new-years-tree-for-desktops/total)](https://github.com/semasertt/new-years-tree-for-desktops/releases)
[![Build](https://github.com/semasertt/new-years-tree-for-desktops/actions/workflows/build.yml/badge.svg)](https://github.com/semasertt/new-years-tree-for-desktops/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A slowly turning 3D tree for the Windows desktop, with snow that settles on the outline of your icons and fireworks at midnight on New Year's Eve.

![Windows desktop with the tree and snow-covered icons](docs/screenshot.jpg)

**[Get it from Microsoft Store](https://apps.microsoft.com/detail/9NDZ8JZNCLW1)** | **[Setup file](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe)** | **[Website](https://semasertt.github.io/new-years-tree-for-desktops/)**

## Features

- **3D tree** with lights, baubles, bows, gingerbread figures and gifts.
- **Snow that fits your icons.** It follows the outline of each icon and slides off once it grows too deep.
- **Countdown and fireworks.** The tree counts down to the New Year and marks midnight with a ten-second display.
- **Personalization.** Recolor a single ornament or an entire set, resize the tree, and place it anywhere on the main screen.
- **Tree styles and color themes.** Choose from five trees, including a tree of lights, and five ready-made palettes.
- **Gifts that open.** Click a box to find a small surprise and a New Year wish.
- **As much snow as you like.** Choose heavy, normal or light snow, or none at all. An empty recycle bin fills up too.
- **Snow or sunshine.** One click melts the snow, another brings it back.
- **Considerate of your PC.** The animation pauses when the desktop is completely covered, when the processor is busy, after three idle minutes, and in battery saver mode. While paused, it hands most of its memory back to Windows.

## Installation

Requires 64-bit Windows 10 (version 1809 or later) or Windows 11.

1. Install it from [Microsoft Store](https://apps.microsoft.com/detail/9NDZ8JZNCLW1), or download and run [`NewYearsTree-Setup.exe`](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe). No administrator rights are required.
2. Open the tree from the Start menu, or from the desktop shortcut that the setup file creates. Opening it again closes it.

A portable zip is available on the [releases page](https://github.com/semasertt/new-years-tree-for-desktops/releases). To uninstall, go to **Settings > Apps**.

> The installer is not code-signed yet, so Windows may display a "Windows protected your PC" message. Each release lists SHA-256 checksums that you can use to verify your download.

## Usage

Hover over the tree to reveal its controls.

| Action | How |
| --- | --- |
| Resize | Scroll over the tree |
| Move | Drag the tree |
| Turn by hand | Scroll sideways with two fingers, or drag with the right mouse button |
| Decorate | Select the pencil, choose a color, then click an ornament. Click outside the tree to finish |
| Recolor a whole set | Select the pencil, choose a type on the right, then a color on the left |
| Switch between snow and sun | Select the sun or snowflake |
| Open a gift | Click a box under the tree |
| Change the tree style, color theme or amount of snow | Right-click the tree |
| Close | Select the cross, or click the tree on the taskbar and choose **Close the tree** |

A short guide appears the first time you open the app. To see it again, or to preview the fireworks, right-click the tree or the tray icon.

## Security and privacy

- Works offline and collects no data. See the [privacy policy](https://semasertt.github.io/new-years-tree-for-desktops/privacy.html).
- Requires no administrator rights and does not start with Windows.
- Reads icon positions through the documented Windows shell interface `IFolderView2`, without accessing the memory of other programs.
- Every release is built from this repository by GitHub Actions.

## Running from source

```
pip install -r requirements.txt
python new_years_tree.py
```

| Option | Purpose |
| --- | --- |
| `--party` | Starts 15 seconds before midnight to preview the fireworks |
| `--demo` | Opens a regular window with sample icons, also on macOS and Linux |

Size, speed, colors and snowfall can be adjusted at the top of `new_years_tree.py`.

## Known limitations

- The tree and snow appear on the main screen only.
- Pressing Win+D may hide them. Minimize windows individually instead.

## Contributing

Bug reports and suggestions are welcome in [Issues](https://github.com/semasertt/new-years-tree-for-desktops/issues). Please include your Windows version, display scale and a screenshot.

## License

Released under the [MIT License](LICENSE). See [THIRD_PARTY.md](THIRD_PARTY.md) for bundled libraries.
