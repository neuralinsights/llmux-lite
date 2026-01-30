#!/bin/bash
#
# LLMux-Lite Installer
# Installs the skill to your Antigravity skills directory
#

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║              LLMux-Lite Installer                         ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo -e "${YELLOW}Detected OS: ${MACHINE}${NC}"

# Find Antigravity skills directory
if [ "$MACHINE" = "Mac" ]; then
    SKILLS_DIR="$HOME/.gemini/antigravity/skills"
elif [ "$MACHINE" = "Linux" ]; then
    SKILLS_DIR="$HOME/.gemini/antigravity/skills"
else
    echo -e "${RED}Unsupported OS. Please install manually.${NC}"
    exit 1
fi

# Check if Antigravity skills directory exists
if [ ! -d "$HOME/.gemini" ]; then
    echo -e "${YELLOW}Creating ~/.gemini directory...${NC}"
    mkdir -p "$SKILLS_DIR"
fi

if [ ! -d "$SKILLS_DIR" ]; then
    echo -e "${YELLOW}Creating skills directory: $SKILLS_DIR${NC}"
    mkdir -p "$SKILLS_DIR"
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SOURCE_DIR="$SCRIPT_DIR/llmux-skill"

# Check if source exists
if [ ! -d "$SOURCE_DIR" ]; then
    echo -e "${RED}Error: llmux-skill directory not found at $SOURCE_DIR${NC}"
    exit 1
fi

# Install destination
DEST_DIR="$SKILLS_DIR/llmux-lite"

# Check if already installed
if [ -d "$DEST_DIR" ]; then
    echo -e "${YELLOW}LLMux-Lite already installed at $DEST_DIR${NC}"
    read -p "Do you want to reinstall? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${BLUE}Installation cancelled.${NC}"
        exit 0
    fi
    rm -rf "$DEST_DIR"
fi

# Copy skill
echo -e "${BLUE}Installing LLMux-Lite to $DEST_DIR...${NC}"
cp -r "$SOURCE_DIR" "$DEST_DIR"

# Make scripts executable
chmod +x "$DEST_DIR/scripts/"*.py

# Verify installation
if [ -f "$DEST_DIR/SKILL.md" ]; then
    echo -e "${GREEN}"
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║              Installation Successful!                      ║"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
    echo -e "Installed to: ${BLUE}$DEST_DIR${NC}"
    echo ""
    echo -e "${YELLOW}Next steps:${NC}"
    echo "  1. Open Google Antigravity IDE"
    echo "  2. The LLMux-Lite skill is now available"
    echo "  3. Try: 'Smart route: Write a Python function'"
    echo ""
    echo -e "${YELLOW}Test the scripts:${NC}"
    echo "  cd $DEST_DIR/scripts"
    echo "  python3 route.py --prompt 'Write Python code'"
    echo "  python3 privacy.py --content 'My SSN is 123-45-6789'"
    echo ""
else
    echo -e "${RED}Installation failed. Please check the error messages above.${NC}"
    exit 1
fi
