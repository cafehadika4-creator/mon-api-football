#!/usr/bin/env bash
# Install the 14 video tools shown in the "14 free tools" reel, on your own computer.
# Needs: Claude Code CLI (`claude`), git, Node.js 18+ (22+ for HyperFrames), Python 3.10+, ffmpeg.
# Run:   bash install.sh            -> the light ones (skills + plugins, a few MB)
#        bash install.sh --all      -> also the big studios (OpenMontage, OpenMotion, Herk, Stickman: several GB)
# Nothing here asks for a key. Keys go in your shell profile or the tool's .env file afterwards (see INSTALL.md).
set -u
ALL=0; [ "${1:-}" = "--all" ] && ALL=1
TOOLS="${CLAUDE_TOOLS_DIR:-$HOME/claude-tools}"
mkdir -p "$TOOLS"
ok()   { printf '\033[32m✔ %s\033[0m\n' "$1"; }
skip() { printf '\033[33m… %s\033[0m\n' "$1"; }
step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing: $1 ($2)"; exit 1; }; }
need claude "install Claude Code first: https://code.claude.com"
need git    "install git"
need npx    "install Node.js 18+"

plugin() {  # marketplace repo, plugin@marketplace
  claude plugin marketplace add "$1" >/dev/null 2>&1 || true
  if claude plugin install "$2" >/dev/null 2>&1; then ok "$2"; else skip "$2: run /plugin install $2 inside Claude Code"; fi
}
skills_add() {  # github repo
  if npx -y skills add "$1" -a claude-code -g -y >/dev/null 2>&1 || npx -y skills add "$1"; then ok "$1"; else skip "$1: npx skills add $1 failed"; fi
}
clone() {  # repo, folder
  if [ -d "$TOOLS/$2/.git" ]; then git -C "$TOOLS/$2" pull -q && ok "$2 updated"
  else git clone -q --depth 1 "https://github.com/$1" "$TOOLS/$2" && ok "$2 cloned to $TOOLS/$2"; fi
}

step "1. claude-video: /watch any video (frames + transcript)"
plugin bradautomates/claude-video watch@claude-video

step "5. YouTube Agent Skill: /yt-script /yt-seo /yt-shorts … (11 skills)"
plugin Jakeschincariol/youtube-agent-skill youtube-agent@youtube-agent-skill

step "6. Instagram Agent Skill: /ig-reel /ig-caption /ig-carousel … (13 skills)"
plugin Jakeschincariol/instagram-agent-skill instagram-agent@instagram-agent-skill

step "7. Video Shotcraft: cinematic product promos"
skills_add Vincentwei1021/video-shotcraft

step "10. Remotion Skills: video in React code"
skills_add remotion-dev/skills

step "11. FFmpeg Skill: local editing, captions, reframe (installs ffmpeg if missing)"
npx -y ffmpeg-skill setup && ok "ffmpeg-skill" || skip "ffmpeg-skill: run npx ffmpeg-skill doctor"

step "13. Claude Shorts: long video -> shorts with captions"
clone AgriciDaniel/claude-shorts claude-shorts
( cd "$TOOLS/claude-shorts" && bash setup.sh && bash install.sh ) && ok "claude-shorts installed" || skip "claude-shorts: see its README (needs ffmpeg, Python, Node)"

step "4. Anything to NotebookLM (needs a Google account logged in to NotebookLM)"
mkdir -p "$HOME/.claude/skills"
if [ -d "$HOME/.claude/skills/qiaomu-anything-to-notebooklm" ]; then ok "already there"
else git clone -q --depth 1 https://github.com/joeseesun/qiaomu-anything-to-notebooklm "$HOME/.claude/skills/qiaomu-anything-to-notebooklm" && ok "anything-to-notebooklm"; fi
echo "   then: cd ~/.claude/skills/qiaomu-anything-to-notebooklm && pip install -r requirements.txt"

step "2. Apify MCP (connector): Instagram/TikTok/YouTube scraping. Needs a free Apify account"
claude mcp add --scope user --transport http apify https://mcp.apify.com >/dev/null 2>&1 && ok "apify MCP added (log in to Apify on first use)" || skip "apify: claude mcp add --transport http apify https://mcp.apify.com"

step "3. YouTube MCP (connector): channel and video stats. Needs YOUTUBE_API_KEY"
if [ -n "${YOUTUBE_API_KEY:-}" ]; then
  claude mcp add --scope user youtube -e YOUTUBE_API_KEY="$YOUTUBE_API_KEY" -- npx -y zubeid-youtube-mcp-server >/dev/null 2>&1 && ok "youtube MCP added" || skip "youtube MCP"
else
  skip "set YOUTUBE_API_KEY first (Google Cloud > YouTube Data API v3), then re-run"
fi

if [ $ALL = 1 ]; then
  step "8. OpenMotion: copy the motion of a reference video (432 style skills, ~400 MB)"
  skills_add nexu-io/openmotion
  step "9. Stickman Director: script -> stickman video (~2 GB of assets)"
  clone doorlessai/stickman-video-director stickman-video-director
  echo "   then: open Claude Code in $TOOLS/stickman-video-director and say: Help me install this skill"
  step "12. Herk Edit Kit: reels and shorts editing with HyperFrames (~800 MB)"
  clone nateherkai/herk-edit-kit herk-edit-kit
  ( cd "$TOOLS/herk-edit-kit" && npm install --silent ) && ok "herk-edit-kit deps" || skip "herk-edit-kit: npm install failed"
  step "14. OpenMontage: full video studio (~170 MB + Python/Node deps)"
  clone OpenMontageInc/OpenMontage OpenMontage
  echo "   then: cd $TOOLS/OpenMontage && follow README 'Quick start' (make setup)"
else
  step "Skipped the 4 big studios (OpenMotion, Stickman, Herk, OpenMontage). Run: bash install.sh --all"
fi

printf '\nDone. Restart Claude Code, then type /plugin and /mcp to see what is installed.\n'
