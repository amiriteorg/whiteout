#!/usr/bin/env bash
# sheet.sh OUT IN1 IN2 IN3 IN4: 2x2 contact sheet
ffmpeg -v error -y -i "$2" -i "$3" -i "$4" -i "$5" -filter_complex "[0]scale=960:540[a];[1]scale=960:540[b];[2]scale=960:540[c];[3]scale=960:540[d];[a][b]hstack[x];[c][d]hstack[y];[x][y]vstack" "$1"
