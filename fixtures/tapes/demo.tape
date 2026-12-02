# Renders documentation/assets/demo.gif. Run from the repository root: vhs fixtures/tapes/demo.tape
# Needs: brew install vhs, and a virtual environment in .venv with the package installed.
Output documentation/assets/demo.gif

Set Shell "zsh"
Set FontSize 20
Set Width 1200
Set Height 560
Set Padding 30
Set TypingSpeed 40ms

Hide
Type "setopt interactive_comments && export PATH=$PWD/.venv/bin:$PATH && PROMPT='> ' && cd examples/customer-support && clear"
Enter
Show

Type "# 1. The scenario passes"
Enter
Type "pytest -k authorized -q --no-header -p no:cacheprovider -p no:warnings"
Enter
Sleep 3s

Type "clear"
Enter
Type "# 2. The agent changes: it now asks for confirmation again"
Enter
Type `sed -i '' 's/"confirmed") != "yes"/"confirmed") != "maybe"/' support_agent.py`
Enter
Sleep 2s

Type ""
Enter
Sleep 1s

Type "# 3. The same scenario fails, with diagnostics"
Enter
Type "pytest -k authorized -q --no-header --tb=short -p no:cacheprovider -p no:warnings"
Enter
Sleep 10s

Hide
Type "git checkout support_agent.py && cd ../.."
Enter
Sleep 1s
