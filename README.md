# cool-n-uke

The Cool and Uke website (www.coolanduke.org), published with GitHub Pages.

GitHub builds the site with [Jekyll](https://jekyllrb.com/) automatically
every time a change is committed to `main`. The live site updates a minute or
two later. Nothing needs to be installed to edit it.

## Adding a song to The Bench Songs page

Do all of this in your web browser on github.com, in this repository.

1. **Upload the PDF.** Open the `bench` folder, click **Add file → Upload
   files**, drag the PDF in, and click **Commit changes**.
   Use a simple file name: lower case, no spaces (use `_` instead), e.g.
   `stand_by_me.pdf`.
2. **Add it to the list.** Open `_data/bench.yml` and click the pencil icon
   (Edit). Copy an existing entry, paste it on new lines, and change it, e.g.

   ```yaml
   - title: Stand By Me
     file: stand_by_me.pdf
     date: 19/06
   ```

   The `file` must match the uploaded file name exactly. Order doesn't matter,
   because the page sorts the songs A–Z itself. The comments at the top of the
   file explain the optional settings (`highlight`, `hidden`).
3. Click **Commit changes**.

To remove a song, delete its entry from `_data/bench.yml` (and the PDF from
`bench`, if it's no longer wanted).

If the site doesn't update, open the **Actions** tab: a red cross means the
build failed, and clicking it shows why. The usual cause is a mistake in
`bench.yml`, such as missing spaces at the start of a line or a title with a
colon that isn't in "double quotes".

## How the site is put together

- `_layouts/default.html`: the shared page template (header, menu, footer).
- `_data/navigation.yml`: the menu items.
- `_data/bench.yml`: the Bench Songs list.
- `the-bench-songs.html`: built from the template and `bench.yml`.
- The other `.html` pages are copied to the site exactly as they are (they have
  no `---` header). They can be moved onto the template one at a time.
- `bench/`, `uploads/`, `assets/`, `files/`: PDFs, images, styles and scripts.

## Everything Everywhere songbook

`uploads/everything_everywhere.pdf` holds every song from every songbook once,
A to Z, with a cover and contents. It is built from the other songbook PDFs in
`uploads/`, so rebuild it after changing or adding a songbook (Linux; needs
poppler-utils, ghostscript, tesseract-ocr and chromium):

```sh
python3 tools/build_everything_everywhere.py
```

To add a new songbook, add it to `BOOKS` at the top of the script. The script
lists every song and which book it was taken from, so check that list.

## Previewing locally (optional)

Needs Ruby. Then:

```sh
bundle install
bundle exec jekyll serve
```

and open http://localhost:4000/the-bench-songs.html.
