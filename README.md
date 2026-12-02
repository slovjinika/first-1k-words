# lrn · Word Trainer

A lightweight, open-source vocabulary trainer that lives in **a single HTML file**. No build step, no dependencies, no accounts, no tracking. Load your own word list, and lrn quizzes you with multiple-choice and typed answers, reads words and example sentences aloud, and adapts its difficulty to how well you are doing.

It was built with Android in mind (open it in Chrome and add it to your home screen), but it works in any modern browser.
![lrn](img/image.jpg)

## Features

- **Smart mode (default).** The trainer decides on its own how many repetitions each word needs and how many words are in rotation, based on your recent answers. A manual mode with fixed settings is also available.
- **A rotating "circle" of words.** You practice a small set of words at a time. A word leaves the circle when it is learned, and a new one takes its place, so the circle stays full until your whole dictionary is mastered.
- **Two directions.** Translation → English, or English → translation.
- **Multiple choice or typing.** Up to 8 answer options per question, plus a free-text field.
- **Text-to-speech.** Auto-pronounce the word and/or all example sentences, a slow-speed button, and several voice engines with automatic fallback.
- **Example sentences.** The target word is masked in the examples until you answer. The examples list can be collapsed, or the whole block can be turned off in settings.
- **Collapsible settings panel** to keep the screen clean while you practice.
- **Any language pair.** Your dictionary can contain translations in any number of languages; lrn builds the language selector from your file.
- **22 interface languages**, English by default.
- **Everything is saved in your browser** (dictionary, progress, settings, statistics). No server involved.

## Quick start

1. Download `index.html` (or open the hosted version, e.g. via GitHub Pages).
2. Open it in your browser.
3. Tap **Choose JSON file** and select your dictionary (see [Dictionary format](#dictionary-format)).
4. Start answering. Your progress is stored automatically.

On Android, open the file in Chrome, then use the menu to add it to the home screen. Note that browsers store data per origin, so if you open the file from a different location or browser, your saved progress will not be there.

## Dictionary format

A dictionary is a JSON array. Only `en` is required. Every other string key (except `example`) is treated as a translation language and shows up in the language selector automatically.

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

- `en` — the English word or phrase (required).
- any other key (`ua`, `ru`, `de`, `es`, `pl`, `fr`, ...) — the translation in that language. Words that lack a translation for the selected language are simply skipped.
- `example` — optional English example sentences, separated by ` / `.

Language codes are free-form. Known codes are shown with their native name (for example `de` → Deutsch); unknown codes are shown in uppercase.

## How the learning logic works

### Smart mode

- A repetition only counts when you answer correctly **on the first try**. A mistake in a round does not add progress and makes that word harder.
- **Repetitions needed** depend on your accuracy over the last 20 answers: 3 at 90%+, 4 at 80%+, 5 at 70%+, otherwise 7. Each round with a mistake adds 2 more repetitions for that specific word (up to +8, capped at 15 in total).
- **Circle size** starts at 10 words and is re-evaluated every 5 answers, staying between 6 and 30: it grows when you are doing well and shrinks when you struggle.
- Words you have often missed are shown more frequently.

### Manual mode

You choose the number of repetitions (1–20) and the circle size (5–50) yourself. Every correct answer counts as a repetition.

## Text-to-speech

The default **Auto** option tries StreamElements, then Google (US and UK), then Youdao, and finally falls back to the device's built-in speech synthesis. You can also pick a specific engine, change the speaking speed, or press the turtle button to hear a word slowly.

The online engines need an internet connection. The system engine works offline, but voice quality depends on your device.

## Data and privacy

lrn runs entirely in your browser and talks to no server of its own. Data is kept in `localStorage`:

| Key | Contents |
| --- | --- |
| `wt_dict_v13` | the loaded dictionary |
| `wt_progress_v13` | repetitions per word |
| `wt_active_v13` | words currently in the circle |
| `wt_smart_v14` | smart-mode data (mistakes, mastered words, recent answers, circle size) |
| `wt_totals_v13` | total correct / wrong answers |
| `wt_settings_v13` | all settings |

The only network requests are the text-to-speech engines listed above, which receive the text being pronounced. Choose the **System** engine if you want to avoid that.

Clearing your browser's site data erases your progress.

## Interface languages

English, Українська, Русский, Polski, Deutsch, Español, Français, Italiano, Português, Türkçe, Čeština, Nederlands, Română, Svenska, Български, Magyar, Indonesia, Tiếng Việt, 中文, 日本語, 한국어, العربية (right-to-left layout supported).

## Contributing

Contributions are very welcome, especially new and improved translations.

### Add or improve an interface language

Everything lives in one file, so there is nothing to set up. In the `<script>` section:

1. Find `KEYS` and `PACKS`. Add a line to `PACKS` with your language code and a list of strings **in the same order as `KEYS`**. Keep placeholders such as `{n}`, `{max}`, `{c}`, `{w}`, `{size}`, `{base}`, `{acc}` and `{name}` unchanged.
2. Add the native name of the language to `UI_NAMES` (the language selector).
3. Add the name to `LANG_NAMES` so the language is recognised when it appears as a dictionary key.

Any string you leave out falls back to English, so partial translations are fine. Several existing translations were written without a native speaker review, so corrections are appreciated.

For right-to-left languages, add the code to the direction check in `applyUiLanguage()`.

### Code contributions

- Plain HTML, CSS and JavaScript in a single file. No frameworks, no build tools.
- The code is written in a conservative ES5 style to stay compatible with older Android WebViews. Please keep it that way.
- Keep the app usable offline, apart from the optional online TTS.
- Open an issue before starting large changes, so we can agree on the direction.

### Ideas

- Time-based spaced repetition
- Export and import of progress
- More interface languages (for example Greek, Hindi, Hebrew)
- Per-word statistics screen

## License

This project is open source. See the [LICENSE](LICENSE) file for details.
