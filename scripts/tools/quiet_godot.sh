#!/usr/bin/env bash
# Runs a windowed Godot capture without sound, giving keyboard focus back each time Godot takes it.
# Usage: quiet_godot.sh <godot> [args...]   (exit status: Godot's own)
set -uo pipefail
godot=$1; shift
"$godot" --audio-driver Dummy "$@" &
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
