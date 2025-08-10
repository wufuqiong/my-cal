

### Dev Env Setup
#### Install Homebrew and iTerm2
```shell
sudo xcode-select --install\n
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/master/install.sh)"\n
/bin/zsh -c "$(curl -fsSL https://gitee.com/cunkai/HomebrewCN/raw/master/Homebrew.sh)"
brew install iterm2
```

#### [Optional] Install oh-my-zsh
```shell
sh -c "$(curl -fsSL https://raw.github.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"\n
brew install zsh-autosuggestions
```
Add 'zsh-autosuggestions' in .zshrc

#### Install Python3.8, pip and venv
```shell
brew install pyenv
brew install openssl
export PYTHON_BUILD_HOMEBREW_OPENSSL_FORMULA=openssl@3
curl -OL https://www.python.org/ftp/python/3.8.10/Python-3.8.10.tar.xz --output ~/Downloads/Python-3.8.10.tar.xz
pyenv install ~/Downloads/Python-3.8.10.tar.xz
```

#### Create venv and install pip libs
```shell
python3.8 -m venv ~/my-cal
source ~/my-cal/bin/activate
pip install pyobjc pyobjc-core pyobjc-framework-EventKit
```

### How to run the script
1. Add the children info in children.csv refer to the existed example.
2. Run the script with ```python3 calendar_exporter.py --children-info="./children.csv"``` like below:
```shell
(my-cal) ➜  my-cal python3 calendar_exporter.py --children-info="./children.csv"
Query date range: 2025-07-01 to 2025-07-31
Writing to children_result_20250810_132238.md   >>> A markdown formated file with tables for each child.
Successfully got 40 events.
Saved in path: calendar_export_20250810_132238.csv   >>> A csv (open with Excel) of Calendar events.
Date range 2025-07-01 to 2025-07-31
(my-cal) ➜  my-cal
```
3. Recommend to use a Markdown Viewer to view the children result.
    - Bear
    - Notion
    - Macdown
    ...
