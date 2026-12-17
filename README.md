# Atlas Learn

Practice the engineering decisions behind code you ship. Predict an outcome,
explain the mechanism, then try it in another setting. Switch between local
assistants without losing the open question. The lesson database stays on
your machine and outside this directory.

See the [roadmap](ROADMAP.md) for what the evidence means and what's next.

## Try it

Use Python 3.10+ with SQLite. No pip packages, account or Git checkout are
required by Atlas. [Download the versioned ZIP and its matching signature](https://github.com/Kuba0517/atlas-learn/releases/latest).
Follow the verification instructions below before running downloaded code.
Extract the ZIP into a fresh directory, keeping the hidden skill directories.
Open the extracted `atlas` folder as its own workspace.

Run these from that directory. On Windows you can use `py -3` in place of
`python3`.

```sh
python3 -B atlas.py demo
python3 -B dashboard.py
```

Open the private link printed by the second command. It changes each time
the dashboard starts. Keep the terminal open and use Ctrl+C to stop.
Atlas listens on loopback. Keep the link private and never forward its port.

### Try the message delivery lab

From the Atlas folder, run this instead of the read-only dashboard.

```sh
python3 -B dashboard.py --lab
```

Open the printed private link. Predict the number of committed writes in
each run, then choose **Run both cases**. The first acknowledgement is
the only change. Atlas executes both queues against fresh in-memory SQLite
tables and saves your guesses, observed counts and delivery order locally.
Use **Replay** and **Step** to inspect what happened to each message.

A miss gives you another batch. A match opens a separate explanation
question. Use the command in the sidebar to continue with a tutor. Only
the two counts are machine-checked. The tutor still assesses the mechanism,
transfer and delayed recall. Each profile has one continuing lab lesson.

- In an assistant, use `$learn lab` in Codex or `/learn lab` in Claude Code
  or a compatible Devin client. Give your two predictions when asked.
- In a terminal, `python3 -B atlas.py lab` opens the lesson. Run
  `python3 -B atlas.py predict TURN A B` with its turn and your two integer
  counts (0–99). Use `python3 -B atlas.py trace` for the latest saved pair
  or append the prediction turn number for an earlier pair.
- For regular chat, start the lab, then use `python3 -B atlas.py chat ID`
  with its lesson ID. Enter counts locally. Run the same command again
  to continue with the tutor after a match.

The default dashboard remains read-only. Starting with `--lab` opens or
creates the lesson and enables local submission of counts for its pending
turn. Keep the link private. Starting the lab adds a table and a guard
against skipping a prediction. Use 0.3 or later across clients sharing a
profile. Existing lessons and review dates are preserved.

### Continue in an assistant

Use a local session in the same folder and under the same OS account.
Keep personal and professional installations on their respective machines.
A client might require workspace trust before it can discover the skill.

| Client | Try a lesson | Practice next | Reviews only |
|---|---|---|---|
| [Devin CLI](https://docs.devin.ai/cli/extensibility/skills/overview) | `/learn demo` | `/learn next` | `/learn review` |
| [Devin Desktop, Devin Local](https://docs.devin.ai/desktop/devin-local/customizations) | `/learn demo` | `/learn next` | `/learn review` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `/learn demo` | `/learn next` | `/learn review` |
| [Codex](https://developers.openai.com/codex/skills/) | `$learn demo` | `$learn next` | `$learn review` |

Replace `demo` with a topic such as `why retries duplicate payments`.
Answer in your own words. Use `status` for the lesson list and `resume 2` to
choose a particular lesson. The agent grades the explanation. Check uncertain
claims with an independent test or source. Atlas records a short assessment
and schedules a fresh example after 2 days, then 7 and 21 days after successful
reviews. A review miss restarts at 2 days.

### Daily practice

Run `python3 -B atlas.py next` or use the assistant command above. The
oldest due review comes first, then the most recently active unfinished
lesson. With nothing ready, Atlas returns `empty`, `waiting` with the next
date, or `complete`. Use `resume` for the latest available question regardless
of priority. Reading a question never records an attempt.

The default dashboard opens **Today** when a review is due. Otherwise it opens
**Map**. Choose Today to pick a question and copy its command. Map and
Activity expose past answers. For a cold attempt, use a fresh chat and
keep those views closed. The local dashboard still loads your history.
Activity groups lessons by their latest review after transfer, so a miss
remains visible until the next successful review.

**For integrations upgrading from 0.1**, due questions omit `goal`,
`concepts` and `evidence` to avoid giving away the solution. Only
`id`, `turn`, `phase`, `due` and `question` are returned. The database
format is unchanged.

### Regular Claude or another chat

Run `python3 -B atlas.py chat` in your own terminal after starting a lesson.
It follows the same order as `next`. Use `chat 2` for a specific lesson.
Inspect the prompt for that single question. Copy only the approved text to
your chat. Answer there, then paste the suggested single JSON line back at
the Atlas prompt. Review it and type `yes` to save. A cancellation or a stale
turn leaves the current lesson intact. Keep this terminal open during the
exchange. Neither the database nor the dashboard link belongs in chat.

## Private data

The default database is `~/.local/share/atlas-learn/practice.sqlite3` on
Linux and macOS, or `%LOCALAPPDATA%\atlas-learn\practice.sqlite3` on Windows.
To use another location, set `ATLAS_HOME` to the same absolute, local,
unsynced folder for each process, including any editor. Keep it outside
all source trees. On POSIX, the directory and database must be owner-only.
On Windows use private user ACLs. Use an encrypted device and approved backups.
The database itself is plain SQLite. Atlas has no cloud sync or telemetry.

- Anyone with your OS access may be able to read these records. A shared
  machine with several people using one account is unsuitable.
- A coding assistant can send prompts, command arguments, output or chat
  context to its provider. Other local software may log process arguments.
  Use only approved work identities and synthetic examples. Grant access
  only to the engine and its data directory. Keep credentials, corporate
  repositories, raw logs, source and customer information out of lessons.
- Enforce filesystem, connector and network restrictions through managed
  controls. The skill instructions alone cannot constrain a tool-enabled agent.
  Keep cloud handoff and remote execution disabled for local practice.
- Map labels indicate a past pass, a current exercise or a suggestion.
  Matching labels connect lessons. Inspect the dated evidence for actual recall.

## Releases and updates

A separate command makes an explicit HTTPS request to GitHub's public latest
release endpoint. It reads no lesson records and sends no GitHub credentials.
GitHub can see ordinary connection metadata. Skip this step where public
access is restricted and use an approved internal distributor instead.

```sh
python3 -B updates.py --check
```

Download the attached `atlas-X.Y.Z.zip` and `.zip.sig` to the same folder.
Use the named release asset. GitHub's auto-generated source archives have
different bytes. Check the version and release notes before installing.

**First install.** Obtain the public `release_signers` file from a trusted
channel. Confirm its key fingerprint independently with the publisher or your
administrator. A key distributed alongside an untrusted ZIP cannot establish
the publisher's identity by itself. With OpenSSH, run the following in a
POSIX shell, using the correct version. On Windows, input redirection for
this command works in cmd.exe.

```sh
ssh-keygen -Y verify -f release_signers -I atlas -n atlas-release -s atlas-0.3.0.zip.sig < atlas-0.3.0.zip
```

**Updates.** From an existing trusted installation, use its pinned key to
verify the new ZIP locally. For example, to upgrade from 0.2.0, run

```sh
python3 -B updates.py --verify /path/to/atlas-0.3.0.zip
```

Stop the old dashboard, close active sessions and make a local backup of the
private data directory. Extract the verified archive into a new directory.
Keep the same data location. Run `python3 -B atlas.py status` to confirm your
lessons before retiring the old directory. Do not copy data into an update.
No installer runs automatically.

## Development

Run `python3 -B -m unittest -v` from the root. Tests use temporary records.
The tracked-file allowlist in `.gitignore` protects against accidental additions.
Review the exact files and commit contents before releasing.
