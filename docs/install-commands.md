# 各 Agent 的安装指令

把本仓库的全部 Skill 装进目标项目的指令，按目标 Agent 列出。在目标项目根目录执行。

基于 Skills CLI 1.10.0。Skills CLI 支持的 Agent 会增减，本表与实际不符时以 CLI 为准（可先运行 `npx --yes skills add --help` 确认参数）。

## 实测范围

- **安装已实测**：Claude Code 路径实测通过，全部 27 个 Skill、90 个文件复制完整，子目录齐全。
- **会话里的调用只试过 Claude Code**：其余 Agent 能否按名称加载并执行这些 Skill，没有试过。
- **接入只支持 Claude Code 和 Codex**：`vp-onboard` 写项目入口文件目前只有这两个 Agent 的写法（Claude Code 写 `CLAUDE.md`，Codex 写 `AGENTS.md`）。Codex 路径未实测。其他 Agent 装上 Skill 后，入口文件放在哪里需要自己指定。

## 常用指令

Claude Code：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent claude-code --copy -y
```

Codex（未实测）：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent codex --copy -y
```

OpenCode：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent opencode --copy -y
```

Qoder（中国版把取值换成 `qoder-cn`）：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent qoder --copy -y
```

Cursor：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent cursor --copy -y
```

Trae（中国版把取值换成 `trae-cn`）：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent trae --copy -y
```

GitHub Copilot：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent github-copilot --copy -y
```

CodeBuddy：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent codebuddy --copy -y
```

码道 CodeArts Agent：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent codearts-agent --copy -y
```

同时装给多个 Agent，取值用空格隔开。例如 Claude Code 和 Qoder：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent claude-code qoder --copy -y
```

## 其他 Agent

把下面指令里的 `<取值>` 换成下表中的 `--agent` 取值：

```bash
npx --yes skills add Jin-sjh/VibePaper --skill "*" --agent <取值> --copy -y
```

几点说明：

- 安装目录相同的 Agent 读的是同一份文件，装一次就都能用。多个取值共用 `.agents/skills/`。
- 不要用 `--agent "*"` 代替具体取值。它只装给项目里已经有对应目录的 Agent，其余的会被跳过，不报错。
- OpenClaw、AstrBot、Eve 的安装目录不带点号，分别是项目根下的 `skills/`、`data/skills/`、`agent/skills/`，注意不要和项目自己的同名目录冲突。
- 本仓库 Skill 前缀为 `vp-`，与代码版 VibeRigor（`vr-` 前缀）的 Skill 可以并存于同一项目，入口文件里的受管区块互不干扰。
- 安装会在项目根生成 `skills-lock.json`；装进项目的 Skill 不要手改，重装会不提示地覆盖。

## Agent 对照表

| Agent | `--agent` 取值 | 安装目录 |
|---|---|---|
| AdaL | `adal` | `.adal/skills/` |
| AiderDesk | `aider-desk` | `.aider-desk/skills/` |
| Amp | `amp` | `.agents/skills/` |
| Antigravity | `antigravity` | `.agents/skills/` |
| Antigravity CLI | `antigravity-cli` | `.agents/skills/` |
| AstrBot | `astrbot` | `data/skills/` |
| Augment | `augment` | `.augment/skills/` |
| Autohand Code CLI | `autohand-code` | `.autohand/skills/` |
| IBM Bob | `bob` | `.bob/skills/` |
| Claude Code | `claude-code` | `.claude/skills/` |
| Cline | `cline` | `.agents/skills/` |
| CodeArts Agent | `codearts-agent` | `.codeartsdoer/skills/` |
| CodeBuddy | `codebuddy` | `.codebuddy/skills/` |
| Codemaker | `codemaker` | `.codemaker/skills/` |
| Code Studio | `codestudio` | `.codestudio/skills/` |
| Codex | `codex` | `.agents/skills/` |
| Command Code | `command-code` | `.commandcode/skills/` |
| Continue | `continue` | `.continue/skills/` |
| Cortex Code | `cortex` | `.cortex/skills/` |
| Crush | `crush` | `.crush/skills/` |
| Cursor | `cursor` | `.agents/skills/` |
| Deep Agents | `deepagents` | `.agents/skills/` |
| Devin for Terminal | `devin` | `.devin/skills/` |
| Dexto | `dexto` | `.agents/skills/` |
| Droid | `droid` | `.agents/skills/` |
| Eve | `eve` | `agent/skills/` |
| Firebender | `firebender` | `.agents/skills/` |
| ForgeCode | `forgecode` | `.forge/skills/` |
| fx | `fx` | `.agents/skills/` |
| Gemini CLI | `gemini-cli` | `.agents/skills/` |
| GitHub Copilot | `github-copilot` | `.agents/skills/` |
| Goose | `goose` | `.goose/skills/` |
| Grok Build | `grok` | `.grok/skills/` |
| Hermes Agent | `hermes-agent` | `.hermes/skills/` |
| iFlow CLI | `iflow-cli` | `.iflow/skills/` |
| inference.sh | `inference-sh` | `.inferencesh/skills/` |
| Jazz | `jazz` | `.jazz/skills/` |
| Junie | `junie` | `.junie/skills/` |
| Kilo Code | `kilo` | `.agents/skills/` |
| Kimchi | `kimchi` | `.kimchi/skills/` |
| Kimi Code CLI | `kimi-code-cli` | `.agents/skills/` |
| Kiro CLI | `kiro-cli` | `.kiro/skills/` |
| Kode | `kode` | `.kode/skills/` |
| Lingma | `lingma` | `.lingma/skills/` |
| Loaf | `loaf` | `.agents/skills/` |
| MCPJam | `mcpjam` | `.mcpjam/skills/` |
| MiniMax Code | `minimax-code` | `.minimax/skills/` |
| Mistral Vibe | `mistral-vibe` | `.vibe/skills/` |
| Moxby | `moxby` | `.moxby/skills/` |
| Mux | `mux` | `.mux/skills/` |
| Neovate | `neovate` | `.neovate/skills/` |
| Ona | `ona` | `.ona/skills/` |
| OpenClaw | `openclaw` | `skills/` |
| OpenCode | `opencode` | `.agents/skills/` |
| OpenHands | `openhands` | `.openhands/skills/` |
| Pi | `pi` | `.agents/skills/` |
| Pochi | `pochi` | `.pochi/skills/` |
| Posit Assistant | `posit-assistant` | `.posit/assistant/skills/` |
| PromptScript | `promptscript` | `.agents/skills/` |
| Qoder | `qoder` | `.qoder/skills/` |
| Qoder CN | `qoder-cn` | `.qoder/skills/` |
| Qwen Code | `qwen-code` | `.qwen/skills/` |
| Reasonix | `reasonix` | `.reasonix/skills/` |
| Replit | `replit` | `.agents/skills/` |
| Roo Code | `roo` | `.roo/skills/` |
| Rovo Dev | `rovodev` | `.rovodev/skills/` |
| Sarvam Code | `sarvam-code` | `.agents/skills/` |
| Tabnine CLI | `tabnine-cli` | `.tabnine/agent/skills/` |
| Terramind | `terramind` | `.terramind/skills/` |
| Tinycloud | `tinycloud` | `.tinycloud/skills/` |
| Trae | `trae` | `.trae/skills/` |
| Trae CN | `trae-cn` | `.trae/skills/` |
| Universal | `universal` | `.agents/skills/` |
| Warp | `warp` | `.agents/skills/` |
| Windsurf | `windsurf` | `.windsurf/skills/` |
| ZCode | `zcode` | `.zcode/skills/` |
| Zed | `zed` | `.agents/skills/` |
| Zencoder | `zencoder` | `.zencoder/skills/` |
| Zenflow | `zenflow` | `.zencoder/skills/` |
