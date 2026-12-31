# Assorted Scripts

A collection of utility scripts to automate tasks, process media, and streamline daily workflows. From AI-driven translation and video metadata analysis to audiobook processing and Git automation, these lightweight tools are designed to handle common development and media tasks efficiently.

## Table of Contents

- [Credit Card Utilities](#credit-card-utilities)
- [Disable Windows Annoyances](#disable-windows-annoyances)
- [Extract Subtitles](#extract-subtitles)
- [Git Projects Automation](#git-projects-automation)
- [POS Translate](#pos-translate)
- [Remove High Bitrate Audio](#remove-high-bitrate-audio)
- [Split M4B](#split-m4b)
- [SVG to PNG Converter](#svg-to-png-converter)
- [Subtitle Translate](#subtitle-translate)
- [Teams Notify](#teams-notify)
- [VHDX Compactor](#vhdx-compactor)
- [Video Metadata Analyzer](#video-metadata-analyzer)
- [WebSocket Client and Server](#websocket-client-and-server)
- [Zip to 7z Converter](#zip-to-7z-converter)

## Credit Card Utilities

This script (`credit_card_utils.py`) is a Python-based tool to validate and generate credit card numbers using the Luhn algorithm.

For more details, see the [Credit Card Utilities README](CreditCardUtils/README.md).

## Disable Windows Annoyances

This script (`DisableWindowsAnnoyances.ps1`) is a PowerShell tool that disables Windows UAC prompts and other interruptions, designed to be run repeatedly by a scheduled task.

For more details, see the [Disable Windows Annoyances README](DisableWindowsAnnoyances/README.md).

## Extract Subtitles

This script (`extract_subs_as_srt.py`) is a Python-based tool to extract subtitles from MKV files and convert them from ASS to SRT format.

For more details, see the [Extract Subtitles README](ExtractSubs/README.md).

## Git Projects Automation

This script (`git_projects.py`) is a Python-based tool for executing Git commands across multiple local repositories associated with specific projects.

For more details, see the [Git Projects Automation README](Git-Projects/README.md).

## POS Translate

This script (`pos_translate.py`) is a Python-based tool to translate POS (Point of Sale) terminal UI text and payment prompts into multiple languages using the Gemini API.

For more details, see the [POS Translate README](POSTranslate/README.md).

## Remove High Bitrate Audio

This script (`remove_high_bitrate_audio.py`) is a Python-based tool to remux video files and remove EAC3, DTS, and other high-bitrate or lossless audio tracks safely when an AAC fallback track is present.

For more details, see the [Remove High Bitrate Audio README](RemoveHighBitrateAudio/README.md).

## Split M4B

This script (`split_m4b_chapters.py`) is a Python-based tool to split an M4B audiobook file into individual M4A files, one for each chapter, using `ffmpeg`.

For more details, see the [M4B Splitter README](Split-M4B/README.md).

## SVG to PNG Converter

This script (`svg_to_png.py`) is a Python-based tool for converting SVG files into PNG format with customizable resolution and drag-and-drop support.

For more details, see the [SVG to PNG Converter README](SVG-to-PNG/README.md).

## Subtitle Translate

This collection contains scripts for automated subtitle translation using either Google Translate or context-aware LLMs.

For more details, see the [Subtitle Translate README](SubtitleTranslate/README.md).

## Teams Notify

This script (`teams_notify.py`) is a Python-based tool to forward Windows toast notifications, such as Microsoft Teams messages and calls, to Pushbullet as soon as they arrive.

For more details, see the [Teams Notify README](TeamsNotify/README.md).

## VHDX Compactor

This script (`compact_vhdx.bat`) is a drag-and-drop Windows batch tool to compact `.vhdx` / `.vhd` virtual disks with `diskpart`, reclaiming space left behind by WSL2 distributions and Hyper-V virtual machines.

For more details, see the [VHDX Compactor README](VHDX-compactor/README.md).

## Video Metadata Analyzer

This script (`video_analyzer.py`) is a Python-based tool for analyzing video files within a specified folder and its subfolders, and presenting them in a sorted list based on metadata elements like bitrate, file size, and duration.

For more details, see the [Video Metadata Analyzer README](VideoMetadataAnalyzer/README.md).

## WebSocket Client and Server

These scripts provide a simple way to interact with WebSocket servers and run a basic echo server for testing and development purposes.

For more details, see the [WebSocket README](WebSocket/README.md).

## Zip to 7z Converter

This script (`extract_and_recompress.py`) is a multi-threaded Python-based tool to extract `.zip` files and recompress them to ultra-compressed `.7z` archives.

For more details, see the [Zip to 7z Converter README](ZipTo7z/README.md).

---

More scripts are added to this repository from time to time.
