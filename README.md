# Video Playbook

How Claude edits a video the same way every time: brief, storyboard, edit, check, export, publish.

**Author:** Taofeek Salami

---

## What this is

A set of rules, recipes and tools that any Claude chat can be pointed at, so that videos for a brand look and sound consistent from one edit to the next. Edits are made with ffmpeg on a Mac, from a storyboard file that is approved before anything is rendered.

It is run the same way as my [Data Analysis Playbook](https://github.com/HarjiiBoss/analytics-playbook): one playbook file, templates, check tools, a version history and a backlog issue.

## Status

Version 0.13.0: the repository scaffold, the Mac set-up checked, the design rules for video, the platform figures, the video-folder templates, first versions of the three tools, and the first brand file. Version 1.0 is reached when every recipe has been tested on a real video and written down. The milestones are tracked in the Backlog issue.

## Repository structure

```text
video-playbook/
├── README.md
├── LICENSE
├── requirements.txt
├── playbook/
│   ├── VIDEO_PLAYBOOK.md     the workflow, set-up and version history
│   ├── DESIGN_RULES.md       what goes on screen, and what never does
│   ├── EDITING_CRAFT.md      how shots are cut, timed and finished
│   ├── PLATFORMS.md          sizes, lengths and safe zones per platform, with sources
│   └── platforms.yaml        the same numbers, read by the tools
├── brands/                   one file per brand
├── styles/                   named edit styles
├── recipes/                  one file per editing task, tested before it is written
├── tools/                    new_video.py, make_video.py, check_video.py, common.py
├── templates/                brief, storyboard and publish log templates
└── examples/                 storyboards and stills from finished videos
```

## Set-up

See [Set-up](playbook/VIDEO_PLAYBOOK.md#set-up) in the playbook.

## Licence

The code and text in this repository are released under the [MIT License](LICENSE).

Brand assets and example media (stills, logos and anything taken from someone's footage) are not covered by the MIT License. They belong to their owners and appear here only with permission.

The fonts in `brands/fonts/` are under the SIL Open Font License; each font's licence file is in its folder.
