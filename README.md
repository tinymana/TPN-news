# TPN News

A round-the-clock newscast on The Puppet Network. **The news is real. The anchor is felt.**

Hugh Blue reads current world news with a source on every story. Dash the sock puppet does the roads in Los Angeles, London and Hong Kong.

| Path | What it is |
| --- | --- |
| `index.html`, `site/` | The website. It gets its own stories and London traffic, so it stays current with the PC off |
| `studio/` | The live 3D show: both studios, both puppets, maps, titles |
| `newsroom/` | The desk: finds the news, writes the rundown, records the voices. Runs on the streaming PC |
| `settings.json` | Names, how often it checks, how many stories, which cities |
| `tools/` | Blender exporters and the music maker |

## Run it on the streaming PC

The [TPN Control Center](https://github.com/tinymana/tpn) installs this by itself, keeps it up to date from `files.json`, and starts it 12 minutes before it airs. Its OBS scene is called **News**.

To run it without the Control Center, in PowerShell:

    irm https://raw.githubusercontent.com/tinymana/TPN-news/main/install.ps1 | iex

It uses the voice maker that came with Your Weather Live. Then in OBS add a **Browser source**, 1920 x 1080: `http://127.0.0.1:8007/studio/?obs`, with "Control audio via OBS" on. The first newscast takes a few minutes to record.

Add `&cap` to that address for captions. `http://127.0.0.1:8007/studio/` is the same show with buttons.

## Put the website online

On GitHub: **Settings > Pages > Deploy from a branch > main, / (root)**. It appears at https://tinymana.github.io/TPN-news/.

## Where the news comes from

- **Stories:** [Wikipedia's Current Events](https://en.wikipedia.org/wiki/Portal:Current_events), checked every 10 minutes. Each entry links to the report behind it. Text is CC BY-SA 4.0, so **credit it in the YouTube description**: "Story summaries from Wikipedia contributors, CC BY-SA 4.0."
- **What's big right now:** headlines from Al Jazeera, UN News, DW, France 24 and NPR decide the order. They are never read out.
- **Earthquakes:** US Geological Survey, magnitude 5.5 and up. **On this day:** Wikipedia.
- **Traffic:** California Highway Patrol and Caltrans, Transport for London, Hong Kong's Transport Department.

## What keeps it straight

- No source, no story. A story must also have been on the page for 30 minutes, so a prank edit doesn't air.
- News older than 40 hours drops out. If the desk can't reach the news for 12 hours, it stops instead of repeating old news as new.
- Sexual crimes, suicide and torture are left out.
- Sad stories are read plainly. Jokes and Dash stay away from them.
- From the highway patrol only the type of incident, the road and the place are read, never the officers' notes.

## Two ways to write

**Plain** costs nothing: Hugh reads the one-line report and says who reported it. **With a Claude key** in `.env`, or the one REDACTED already has on this PC, he gets fuller scripts in the show's own words. Code throws out any script with a number or name that isn't in its source, and Claude checks each one against its report in a separate pass that only sees the two. A script that fails is replaced by the plain one. It uses Haiku, and `claude_daily_usd` in `settings.json` is the most it can spend in a day, 25 cents. After that Hugh reads the plain reports until midnight, and the news stays just as fresh. An older `daily_usd` setting is ignored.

## Voices

`newsroom/voices/anchor_ref.wav` and `dash_ref.wav` set how Hugh and Dash sound. Both were designed in ElevenLabs. Swap a file, run `npm run build`, push, and the PC records everything again in the new voice.

## Change the show

    npm install && npm run build && npm test

The models come from `TPN_On_Air.blend` and `TPN_Traffic_On_Air.blend`: see the top of each file in `tools/`.

A Tiny Mana Studios production.
