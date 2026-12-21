# Frontend decisions

Every deviation from the frontend specification (v1.1), with the reason.

## Step 0 (design proof), approved

| Spec says | What was done | Why |
| --- | --- | --- |
| Small hero text in `--ink-3` | `--ink-2` | `--ink-3` is 3.6:1 on Stone and 3.2:1 on Paper, below the 4.5:1 rule in 3.1 |
| Gold used for accents on Paper | Gold only for lines and focus rings on Paper, never small text | 3.35:1 on the Paper background |
| "Analysis failed" in `--status-failed` | Icon and border may use it, the words use `--ink-2` | 4.0:1 to 4.3:1 |
| Short form of the disclaimer | First two sentences, word for word, with "Read full disclaimer" | No short text is given in either specification. Owner to confirm |
| Hero still "painted or rendered" | Ray-marched in code (`design-proof/render/stone.html`) | No downloaded assets, no cost |
| `poster.avif` plus `.webp` | `.webp` only so far | AVIF to be added at build step 6 |
| Results copy | "Demonstration only" line added | No detector exists yet, so example results must say so |

## Build (after approval)

| Spec says | What was done | Why |
| --- | --- | --- |
| Mock service worker for the data | The real backend (mock detectors) is used | It already exists and returns the same shapes |
| React Three Fiber | Plain `three` in one small module (`src/three/GlassStone.ts`), loaded only after the page is idle | Smaller (about 122 KB gzipped, own chunk) and no extra libraries. r3f, drei, postprocessing and gsap were removed |
| Seal drawn live in every tier | A small SVG ring seal in all tiers | Same meaning, no images, no extra WebGL context |
| PDF report, feedback, history, sign-in | Buttons disabled or pages show "coming" | The backend has no such endpoints yet |
| Upload progress percentage | Not built | The upload call does not report progress yet |
| Research questions RQ1 to RQ4 | Wording is a draft in `src/content/research.json` | The table in the main specification was garbled. Owner to confirm |
| Telegram bot link, paper, benchmark and site URLs | Hidden until filled in `src/content/site.ts` | Not yet decided (Section 23). The page says the bot is being set up |
| A chosen file replaces the drop box | To pick another file, remove the first | Keeps one clear state per box. Tests updated |
| `og` image and AVIF posters | Still to add | Need a final design pass |

## Landing redesign (second pass, owner request)

The owner found the first landing page ordinary and supplied a reference video. It was replaced. The earlier "touchstone, gold on basalt" concept from the frontend spec is superseded.

| What | Decision |
| --- | --- |
| Concept | A scroll film: nine full-screen scenes. Each scene stays in place while you scroll through it, then the next one opens over it (circle or arch reveal). Scenes alternate dark and light |
| Theme | Light (Bone) is the default; a toggle in the nav switches to Night and the choice is remembered. In light mode the old dark scenes become a slightly deeper cream |
| Palette | Bone (light) and Night (dark) with one flare colour (vermilion on light, ember orange on dark). Status colours kept separate and tested for contrast |
| Hero | A glass magnifier (plain `three`) that drifts over a voice-note waveform and bends the headline behind it. First version (orange faceted stone with a bar ring) looked like a party poster and was dropped Weak devices and failed WebGL get a still SVG version |
| Motion engine | About 200 lines in `src/sections/film/motion.ts`: lerped scroll, CSS variables per scene, no animation library |
| Tiers | `?tier=a/b/c` still works. Tier C and reduced motion show the same scenes stacked, all content visible |
| Content | Only real project facts. Research questions show "Results will appear here once the evaluation is complete". Nothing invented |
| Still open | OG share image, small favicon sizes, AVIF, Telegram/paper/benchmark/site URLs, owner check of RQ wording, History/Login/Register/Admin pages |

## Landing page, third pass (owner request)

The scroll film was too animated. The landing page is now a quiet single column inside the normal
app shell: no scroll effects, no 3D, no marquee. It keeps the same colours and typeface and replaces
the "scroll film" described above. The Telegram and family voice check sections were dropped, as
neither works yet. The film's files (`src/sections/film`, `src/three`) are unused but kept.

A little motion was then added back: a load fade-up, a one-time scroll reveal, a slowly
breathing waveform and a small card lift, all switched off under reduced motion.

**Final (owner choice):** the film's opening screen (headline, waveform, glass magnifier), then
calm sections with drawn examples. No scroll scenes. Light is now the default on every page.

## Sign-in

`/login` and `/register` are built (argon2, 15-minute access token, 7-day HttpOnly cookie). Added
`/auth/logout`, which the specification does not list. Checks made while signed in are saved to the
account and listed on `/history`, where they can be opened or deleted.

**Owner adjustment:** two film animations returned: the magnifier screen opens into the problem
screen, and the four file types slide sideways mid-page. No other film scenes.

## Feedback and admin

"Report wrong result" saves a report (with the untouched-by-default option to allow the file to be
used for training). `/admin` shows services, model versions and the feedback queue to accounts whose
role is `admin`. An account becomes an admin with `docker compose exec api python make_admin.py <email>`.

## App redesign (December 2026)

Owner asked for a professional, ChatGPT-style app. Every page except the landing page, About and
Privacy now lives in `AppShell` (left sidebar with New check, History, a searchable list of recent
checks grouped by date, and an account menu). Sign in and Sign up are a split-screen page outside
the shell. Check is a composer with type chips; History and Admin are tables with filters, paging,
skeleton loading and empty states. Anonymous visitors see the checks made in the current tab in the
sidebar (kept in sessionStorage only, never sent anywhere).
