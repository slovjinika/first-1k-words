![lrn logo](img/logo-lrn.svg)

# lrn

A lightweight, open-source vocabulary trainer that lives in **a single HTML file**. No build step, no dependencies, no accounts, no tracking. Load a word list and lrn quizzes you with multiple-choice and typed answers, reads words and example sentences aloud, schedules reviews over time, and adapts its difficulty to how well you are doing.

It was built with Android in mind (open it in Chrome and add it to your home screen), but it works in any modern browser.

## Features

- **Smart mode (default).** lrn decides how many repetitions each word needs and how many words are in rotation, based on your recent answers. A manual mode with fixed settings is also available.
- **A rotating "circle" of words.** You practice a small set of words at a time. A word leaves the circle when it is learned and a new one takes its place.
- **Spaced repetition.** Learned words come back for review after 1, 3, 7, 14, 30, 60 and 120 days. A mistake during a review sends the word back to learning. Can be switched off.
- **Export / import progress** as one JSON file (dictionary, progress, statistics and settings) for backups or moving to another device.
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

Opening the file straight from disk (`file://`) works, but browsers do not let a page read neighbouring files, so use your own JSON there. The folder path can be changed in the `BUNDLED_PATHS` constant in the script.

On Android, open the page in Chrome and use the menu to add it to the home screen. Browsers keep data per origin, so opening the file from a different address or browser starts with empty progress. Use export/import to move it.

Suggested repository layout:

```
index.html
vocabulary/us-ua_1000.json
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

## Text-to-speech

The default **Auto** option tries Google (US) first, then StreamElements, Google (UK) and Youdao, and finally falls back to the device's built-in speech synthesis, which picks an installed English voice. You can also choose a specific engine, change the speaking speed, or use the turtle button to hear a word slowly.

The online engines need an internet connection. The system engine works offline, but its quality depends on the voices installed on the device.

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
| `wt_settings_v13` | all settings |

The only network requests are the optional online text-to-speech engines, which receive the text being pronounced, and the same-origin request for the dictionary in the folder. Choose the **System** engine to avoid the online ones. Clearing the site data in your browser erases your progress, so use **Export progress** for backups.

The export file is a JSON object with `"app": "lrn"` and a `data` section holding the keys above. Importing replaces your current data after a confirmation and reloads the page.

## Interface languages

English, Українська, Русский, Polski, Deutsch, Español, Français, Italiano, Português, Türkçe, Čeština, Nederlands, Română, Svenska, Български, Magyar, Indonesia, Tiếng Việt, 中文, 日本語, 한국어, العربية (right-to-left layout supported), हिन्दी.

The strings added most recently (spaced repetition, export/import, auto-advance, dictionary source) are translated only for Ukrainian, Russian, Polish, German, Spanish, French and Hindi, and fall back to English elsewhere. Several translations were written without a native speaker review, so corrections are very welcome.

## Contributing

Contributions are welcome, especially translations.

### Add or improve an interface language

Everything lives in one file. In the `<script>` section:

1. Find `KEYS` and `PACKS`. Add a line to `PACKS` with your language code and a list of strings **in the same order as `KEYS`**. Keep placeholders such as `{n}`, `{max}`, `{c}`, `{w}`, `{size}`, `{base}`, `{acc}` and `{name}` unchanged.
2. Add the native name of the language to `UI_NAMES`.
3. Add the name to `LANG_NAMES` for use as a fallback when a dictionary language is shown.
4. For strings added later, add your translation to the matching entry of `NEW_STRINGS`.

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
