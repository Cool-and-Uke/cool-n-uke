# cool-n-uke

The Cool and Uke website (www.coolanduke.org), published with GitHub Pages.

GitHub builds the site with [Jekyll](https://jekyllrb.com/) automatically
every time a change is committed to `main`. The live site updates a minute or
two later. Nothing needs to be installed to edit it.

## Editing the site (Pages CMS)

The easiest way to edit the site is [Pages CMS](https://pagescms.org), a free
website that shows simple forms instead of code. Nothing needs installing, and
it works in any browser on Windows, Mac or a phone.

**First time:** you need a GitHub account that has been given permission to
edit this repository. Go to <https://app.pagescms.org>, click **Sign in with
GitHub**, and pick the `cool-n-uke` repository.

The menu on the left then lists everything you can change:

| Menu item | What it changes |
|---|---|
| Gigs (Live page) | The gigs on the Live page. Delete a gig once it has happened. |
| Set lists | The download buttons on the Set Lists page. |
| Bench songs | The song list on The Bench Songs page. |
| Song books | The download buttons on the Song Books page. |
| Videos | The video links on the Videos page. |
| *…* page | The words on that page. |

**To add something** (a gig, a song, a set list): open the list, click **Add
an entry**, fill in the boxes, and click **Save**. For a PDF, click the file
box and upload the PDF there. Lists like the bench songs and gigs are sorted
on the page automatically, so the order you add them in doesn't matter.

**To change the words on a page**, open that page and type, as in a word
processor. Leave lines that look like `{% include … %}` or `{: .button}`
alone: they insert the lists and button styles.

Each **Save** updates the live site a minute or two later.

If the site doesn't update, open this repository on github.com and look at the
**Actions** tab: a red cross means the build failed, and clicking it shows why.

### Editing on github.com instead

Every list is a plain text file in `_data/` (`gigs.yml`, `setlists.yml`,
`bench.yml`, `songbooks.yml`, `videos.yml`), and each page is a `.md` file in
the top folder. Each list file starts with notes explaining its entries. Open
the file on github.com, click the pencil icon (Edit), copy an existing entry,
change it, and click **Commit changes**. Upload PDFs with **Add file → Upload
files** into `bench/`, `setlists/` or `uploads/`.

Keep the spaces at the start of each line in the list files, and put text that
contains a colon (:) in "double quotes".

## How the site is put together

- `_layouts/default.html`: the page template (header, menu, footer).
- `assets/site.css`: all the styling. `assets/fonts/`: the fonts.
- `_data/navigation.yml`: the menu.
- `_data/*.yml`: the lists shown on the pages (see above).
- `_includes/`: the small templates that turn those lists into buttons, the
  bench song list and the gig list.
- `*.md`: one file per page, written in Markdown. Each keeps its old address,
  for example `live.md` is published as `live.html`.
- `bench/`, `setlists/`, `uploads/`: PDFs and other downloads.
- `.pages.yml`: the Pages CMS forms.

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

Uses the same Jekyll version and plugins as GitHub Pages. On Debian/Ubuntu:

```sh
sudo apt install ruby ruby-dev build-essential libssl-dev
gem install --user-install bundler
bundle config set --local path vendor/bundle
bundle install
bundle exec jekyll serve
```

and open http://localhost:4000/. The site rebuilds itself when a file changes.
The gems go into `vendor/`, which git ignores.
