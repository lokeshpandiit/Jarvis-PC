# LxH Notch — Windows 11

Original C# / WPF desktop productivity hub with compact hover-to-expand notch, OLED-dark UI, and customizable theme-aware Living Eyes.

## Included source

- Download the complete source archive: [LxH_Notch_Source.zip](./LxH_Notch_Source.zip)
- Open `LxH-Notch/LxH.Notch.sln` after extracting the archive.
- Build with .NET 8 SDK on Windows 11: `dotnet build src/LxH.Notch/LxH.Notch.csproj -c Release`.

## Implemented in this source snapshot

- Notch shell, hover expansion, live clock
- Customizable Living Eyes: theme color, shape, size, spacing, glow, blink speed and pointer tracking option
- Local JSON settings, opt-in text/image clipboard history, File Shelf drag/drop, Focus timer, local Notes
- Basic CPU, RAM, battery and network status

## Still in development

Media session controls and album art, calendar sync/reminders, weather provider, detailed screen-time tracking, installer, system tray, startup integration, phone transfer, and additional converters. Those are not marked as complete and do not display fabricated live data.

This project is stored on a dedicated branch so the existing JARVIS PRO main branch remains unchanged. It is an original LxH implementation; it does not include Vayli proprietary code or branding.
