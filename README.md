# Kanti Tiny for Anki

Hear every card. A small English voice that speaks offline.

**[Hear it](https://kantiai.com/?utm_source=anki&utm_medium=listing)**: type a sentence and listen in your browser.

Select a hundred notes and give them all audio in one step. The voice is made on your computer, with no account, no API key and no limit. The sound files are in your collection, so they sync to your phone.

![A card being read aloud](preview.png)

## Quick start

1. Download `kanti-tts.ankiaddon` from the [latest release](https://github.com/kantiai/kanti-tts-anki/releases/latest) and open it with Anki 23.10 or newer. Restart Anki.
2. Open **Browse** and select your notes.
3. Choose **Edit > Generate Kanti Tiny Audio for Selected Notes**.

## Good to know

- The field **Front** is read, or the first field when a note type has no Front.
- The sound goes to a field called **Audio** if you have one, and otherwise to the end of the field that was read. Change both names in **Tools > Add-ons > Config**.
- Cloze cards are read with the answer in place.
- One **Undo** takes the whole batch back. Running it again replaces the sound and never adds a second one.
- English only.

## What we ran

The packaged file of 1.0.2 in Anki 26.11 on macOS, with no window: basic, cloze and picture-only notes, a second run, undo and redo. 1.0.4 changes only the voice libraries. The packaged one for Apple silicon matches the reference on 50 of 50 sentences. The Windows and Linux libraries are inside and we have not run them in Anki, so please open an issue if one does not start.

## More

- A voice made for your course or product: https://kantiai.com/for-products/
- Source and tests: https://github.com/kantiai/kanti-sdk/tree/main/addons/anki

Apache-2.0. See `NOTICE` and `CMUDICT-LICENSE`.
