![First 1K Words](img/logo-first1kwords.svg)

# First 1K Words

A lightweight, open-source vocabulary trainer in a single HTML file—with no build step, dependencies, accounts, or tracking. Load a word list, and the app will quiz you with multiple-choice and typed answers, read words and example sentences aloud, schedule spaced reviews, reward progress with XP and levels, and adapt its difficulty to your performance.

![First 1K Words](img/screen.jpg)

It was built with Android in mind (open it in Chrome and add it to your home screen), but it works in any modern browser.

## Features

- **Smart mode (default).** lrn decides how many repetitions each word needs and how many words are in rotation, based on your recent answers. A manual mode with fixed settings is also available.
- **A rotating "circle" of words.** You practice a small set of words at a time. A word leaves the circle when it is learned and a new one takes its place.
- **Spaced repetition.** Learned words come back for review after 1, 3, 7, 14, 30, 60 and 120 days. A mistake during a review sends the word back to learning. Can be switched off.
- **XP and levels.** Every correct first-try answer earns XP. Bonuses reward hard words, reviews, typed answers and streaks. See [XP, levels and milestones](#xp-levels-and-milestones).
- **Overall or daily XP.** Show your lifetime XP, or switch to a daily view that starts from zero every day. Your total XP is never lost either way.
- **🍰 Milestones.** A cake appears next to the learned-words counter every time the count reaches a multiple of 25.
- **Export / import progress** as one JSON file (dictionary, progress, XP, statistics and settings) for backups or moving to another device.
- **Two directions.** Translation → English, or English → translation.
- **Multiple choice or typing.** Up to 8 answer options per question, plus a text field. The OK button is grey while the field is empty, blue when there is text, and flashes red with an `ERROR` shake on a wrong answer.
- **Text-to-speech.** Auto-pronounce the word and/or all example sentences, a slow-speed button, several voice engines with automatic fallback.
- **Auto-advance** to the next word after an answer (off by default). It waits until the word and all examples have finished playing.
- **Example sentences.** The word is masked in the examples until you answer. The list can be collapsed, or the whole block can be turned off in settings.
- **Two dictionary sources.** A dictionary from the `vocabulary/` folder next to the page, or your own JSON file saved in the browser. Switch between them in settings.
- **Collapsible settings panel** to keep the screen clean while you practice.
- **Any language pair.** A dictionary can contain translations into any number of languages; lrn builds the language selector from your file.
- **23 interface languages.** Picked from your device language on the first visit, with English as the fallback.
- **Everything is saved in your browser.** No server involved.

## Quick start

1. Put `index.html` where you like (for example GitHub Pages) and open it.
2. If the page is served over HTTP(S) and `vocabulary/us-ua_1000.json` exists next to it, that dictionary is loaded automatically. Otherwise lrn asks you to choose your own JSON file (see [Dictionary format](#dictionary-format)). Your file is remembered in the browser, so you only do this once.
3. Start answering. Progress is stored automatically.

Opening the file straight from disk (`file://`) works, but browsers do not let a page read neighbouring files, so use your own JSON there.

The default dictionary path is set by the `DEFAULT_VOCAB_PATH` constant in the script. To offer several dictionaries in the selector, add `vocabulary/index.json`: an array of file names or of `{ "name": "...", "path": "..." }` objects (an object with a `files` array is accepted too). Without that file, lrn asks the GitHub API for the file list of the project's `vocabulary` folder (see [Data and privacy](#data-and-privacy)).

On Android, open the page in Chrome and use the menu to add it to the home screen. Browsers keep data per origin, so opening the file from a different address or browser starts with empty progress. Use export/import to move it.

Suggested repository layout:

```
index.html
vocabulary/us-ua_1000.json
vocabulary/index.json      (optional list of dictionaries)
README.md
LICENSE
```

## Dictionary format

A dictionary is a JSON array. Only `en` is required.

```json
[
  {
    "en": "apple",
    "ua": "яблуко",
    "de": "Apfel",
    "pl": "jabłko",
    "example": "I eat an apple every day. / She picked an apple from the tree."
  },
  {
    "en": "journey",
    "ua": "подорож",
    "de": "Reise",
    "example": "The journey took three hours."
  }
]
```

- `en` is the English word or phrase (required).
- Translation keys are 2–3 letter language codes such as `ua`, `ru`, `de`, `es`, `pl`, `fr` or `pt-br`. Each code found in the file appears in the language selector, shown by name in the interface language. Words without a translation for the selected language are skipped. Other keys (`id`, `pos`, `note`, ...) are ignored.
- `example` holds optional English example sentences separated by ` / `. `examples`, `ex`, `sentence` and `sentences` are accepted as aliases, and a JSON array is allowed. Only text that contains Latin letters is treated as an example.

## How the learning logic works

### Smart mode

- A repetition counts only when you answer correctly **on the first try**. A mistake in a round adds no progress and makes that word harder.
- **Repetitions needed** depend on your accuracy over the last 20 answers: 3 at 90% or more, 4 at 80%, 5 at 70%, otherwise 7. Each round with a mistake adds 2 repetitions for that specific word (up to +8, at most 15 in total).
- **Circle size** starts at 10 words and is re-evaluated every 5 answers, staying between 6 and 30. It grows when you are doing well and shrinks when you struggle.
- Words you often miss are shown more frequently.
- Words that already had 10 or more repetitions count as learned.

### Manual mode

You choose the number of repetitions (1–20) and the circle size (5–50). Every correct answer counts as a repetition.

### Spaced repetition

Works in both modes. When a word is learned, its first review is scheduled for the next day. Due words get priority in the circle (up to 10 at a time, on top of the normal circle size) and are marked with a review badge. Answering a due word correctly on the first try moves it to the next interval. A mistake lowers its stage by one and sends it back to learning, so it needs about two more correct answers before it is scheduled again.

### XP, levels and milestones

XP is earned only for a correct answer **on the first try**, in both modes. Mistakes never take XP away: a wrong first attempt only resets your streak, and a correct answer after a mistake in the same round earns nothing. This also means that guessing among the options does not pay off.

The XP for one answer is built up like this:

| Step | Effect |
| --- | --- |
| Base | **10 XP** |
| 💪 Hard word | +2 for every earlier round in which you missed this word, up to +8 (tracked in smart mode) |
| 🔁 Review | A due spaced-repetition review adds +5, plus +3 for every stage the word has already reached, so later reviews are worth more |
| ⌨️ Typed answer | The subtotal so far is doubled when you type the answer instead of tapping an option |
| 🔥 Streak | The result is multiplied by a streak bonus: +0.05 for every consecutive first-try answer after the first, up to **×2.0** (reached at 21 in a row) |
| 🎓 New word | +25 XP, added after the multiplier, when the answer completes a word |

After each answer a small badge shows the breakdown, for example `+23 XP ⌨️×2 🔥×1.15`. Hover over the XP bar on a desktop browser to see these rules in the interface language.

**Levels.** Getting from level *L* to the next one costs `100 + 40 × (L − 1)` XP: 100 XP for level 1 → 2, 140 for 2 → 3, 180 for 3 → 4, and so on. In total you reach level 2 at 100 XP, level 3 at 240, level 4 at 420, level 5 at 640 and level 10 at 2,340. The level is calculated from the XP total and is never stored separately. A level-up is announced in the badge with 🎉.

**Overall or daily XP.** A setting in the settings panel chooses what the XP bar shows. lrn always keeps both counters, and the choice never changes how much XP you earn.

- **XP: overall** (default). The ⭐ level and bar come from your lifetime XP. Below the bar, a line shows today's XP and the 📅 level it corresponds to.
- **XP: daily.** The 📅 level and bar come from the XP earned today and start from zero every day. Below the bar, a line shows your lifetime XP total and its ⭐ level.

A new day starts at local midnight. lrn notices it at startup, once a minute while the page is open, and when you return to the tab. Your total XP is not affected. The 🔥 streak is not reset at midnight.

**🍰 Milestones.** When the number of learned words is a multiple of 25 (25, 50, 75, ...), a cake appears in front of the number in the learned counter, for example `Mastered: 🍰 25 / 1170`. At 26 it disappears, and it comes back at 50. The count is live, so if a failed review takes a word back to learning, the cake follows the number.

The **Reset** button clears XP (overall and daily) together with the rest of your progress, so XP cannot be farmed by relearning the same words.

## Text-to-speech

The default **Auto** option uses the device's built-in speech synthesis (an installed English voice) first, and falls back to the online engines if it does not start: Google (US), then StreamElements, Google (UK) and Youdao. You can also choose a specific engine (Browser / WebSpeech US or UK, StreamElements, Google US or UK, Youdao), change the speaking speed, or use the turtle button to hear a word slowly. If a selected online engine fails, lrn tries the browser voice.

The online engines need an internet connection. The browser engine works offline, but its quality depends on the voices installed on the device.

## Data and privacy

lrn runs entirely in your browser and has no server of its own. Data is kept in `localStorage` (cookies are too small for a dictionary):

| Key | Contents |
| --- | --- |
| `wt_dict_v13` | your saved dictionary |
| `wt_progress_v13` | repetitions per word |
| `wt_active_v13` | words currently in the circle |
| `wt_smart_v14` | smart-mode data (mistakes, learned words, recent answers, circle size) |
| `wt_srs_v20` | spaced-repetition schedule |
| `wt_totals_v13` | total correct / wrong answers |
| `wt_xp_v21` | XP: lifetime total, current and best streak, today's XP and its date |
| `wt_settings_v13` | all settings (including the overall / daily XP choice) |

The network requests lrn can make are:

- the optional online text-to-speech engines, which receive the text being pronounced;
- same-origin requests for the dictionary file and for `vocabulary/index.json` in the folder next to the page;
- a request to the GitHub API (`api.github.com`) that lists the project's `vocabulary` folder, made only when `vocabulary/index.json` is not found.

None of them carries your progress, XP or dictionary. Choose a **Browser / WebSpeech** engine to avoid the online text-to-speech ones. Clearing the site data in your browser erases your progress, so use **Export progress** for backups.

The export file is a JSON object with `"app": "lrn"` and a `data` section holding the keys above, except that the saved dictionary is included only if you uploaded one. Importing replaces your current data after a confirmation and reloads the page. The confirmation dialog shows the level and XP stored in the file, or says that the file contains no XP. Files exported before XP was added still import: they simply do not contain XP, so your current XP stays as it is, and files without the daily counter start today's XP from zero. A file saved in daily mode and imported on a later day opens with an empty 📅 bar, because the day has changed; the lifetime XP and its level are still shown below the bar.

## Interface languages

English, Українська, Русский, Polski, Deutsch, Español, Français, Italiano, Português, Türkçe, Čeština, Nederlands, Română, Svenska, Български, Magyar, Indonesia, Tiếng Việt, 中文, 日本語, 한국어, العربية (right-to-left layout supported), हिन्दी.

The strings added most recently (spaced repetition, export/import, auto-advance, dictionary source) are translated only for Ukrainian, Russian, Polish, German, Spanish, French and Hindi, and fall back to English elsewhere. The XP strings are covered like this:

- the **level** label: every interface language except Indonesian;
- the **overall / daily XP** labels and the "Today / Total" lines: Ukrainian, Russian, Polish, German, Spanish, French, Italian, Portuguese and Turkish;
- the **XP rules** tooltip: Ukrainian and Russian.

Several translations were written without a native speaker review, so corrections are very welcome.

## Contributing

Contributions are welcome, especially translations.

### Add or improve an interface language

Everything lives in one file. In the `<script>` section:

1. Find `KEYS` and `PACKS`. Add a line to `PACKS` with your language code and a list of strings **in the same order as `KEYS`**. Keep placeholders such as `{n}`, `{max}`, `{c}`, `{w}`, `{size}`, `{base}`, `{acc}` and `{name}` unchanged.
2. Add the native name of the language to `UI_NAMES`.
3. Add the name to `LANG_NAMES` for use as a fallback when a dictionary language is shown.
4. For strings added later (including the XP strings `level`, `xpHelp`, `xpModeTotal`, `xpModeDaily`, `xpSubTotal` and `xpSubToday`), add your translation to the matching entry of `NEW_STRINGS`. Keep the `{n}` placeholder.

Any string you leave out falls back to English, so partial translations are fine. For right-to-left languages, add the code to the direction check in `applyUiLanguage()`.

### Code contributions

- Plain HTML, CSS and JavaScript in a single file. No frameworks, no build tools.
- Conservative ES5-style code to stay compatible with older Android WebViews.
- Keep the app usable offline, apart from the optional online text-to-speech.
- Open an issue before starting large changes so we can agree on the direction.

### Ideas

- More interface languages (for example Greek, Hebrew)
- Complete translations of the newest strings in every language
- A per-word statistics screen

## License

This project is open source. See the [LICENSE](LICENSE) file for details.
