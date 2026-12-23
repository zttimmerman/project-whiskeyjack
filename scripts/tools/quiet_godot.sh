#!/usr/bin/env bash
# Runs a windowed Godot capture without sound, parked past the corner of the screen (a 4 px sliver stays;
# scripts/debug/QuietWindow.gd), giving keyboard focus back each time Godot takes it. It starts 64 px wide,
# because Godot opens every window fully on screen. Vsync is off: macOS throttles it for a hidden window.
# Usage: quiet_godot.sh <godot> [args...]   (exit status: Godot's own)
set -uo pipefail
godot=$1; shift
# The caller's --resolution (applied after parking), else the project's own viewport size
project=. size="" args=()
while [ $# -gt 0 ] && [ "$1" != -- ]; do
	case "$1" in
		--resolution) size=${2:-}; shift ;;
		--path) project=${2:-}; args+=("$1") ;;
		*) args+=("$1") ;;
	esac
	shift
done
if [ -z "$size" ]; then
	w=$(sed -n 's|^window/size/viewport_width=||p' "$project/project.godot" 2> /dev/null)
	h=$(sed -n 's|^window/size/viewport_height=||p' "$project/project.godot" 2> /dev/null)
	size="${w:-1152}x${h:-648}"
fi
WHISKEYJACK_PARK_WINDOW=$size "$godot" --audio-driver Dummy --disable-vsync --resolution 64x64 --position 99999,99999 \
	${args[@]+"${args[@]}"} "$@" &
pid=$!
trap 'kill "$pid" 2> /dev/null' INT TERM
if [ "$(uname)" = Darwin ]; then
	prev=""
	while kill -0 "$pid" 2> /dev/null; do
		info=$(lsappinfo info -only pid,bundleid "$(lsappinfo front)" 2> /dev/null)
		if [[ "$info" =~ \"pid\"=$pid([^0-9]|$) ]]; then
			[ -n "$prev" ] && open -b "$prev" 2> /dev/null
			sleep 0.1
		else
			# The app in front whenever it isn't this Godot: where focus goes back to
			id=$(sed -n 's/.*[Bb]undle[^=]*="\([^"]*\)".*/\1/p' <<< "$info" | head -1)
			[ -n "$id" ] && prev=$id
			sleep 0.05
		fi
	done
fi
wait "$pid"
