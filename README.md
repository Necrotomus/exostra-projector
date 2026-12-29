# Exostra projector

The screens on the practice-space projector in **Exostra Ate My Babies**. The game reads `feed/feed.txt` from the `main` branch
each time someone walks into the practice space, and every 10 minutes while they are there.

## Refreshing it

`feed/feed.txt` has one line for each screen, in the order they show (24 at most):

    KIND|TITLE|DATE|LINK|PICTURE.jpg

- KIND is `POST`, `REEL` or `EVENT`. DATE may be empty. No `|` inside a title.
- LINK has to start with `https://www.facebook.com/` (the page is facebook.com/exostraband).
- PICTURE is a 960 x 574 JPEG in `feed/`, under 3 MB, named with letters, digits, `_` and `-` only.
  A changed picture needs a new name. `screen()` in `update_feed.py` draws one from a photo.
- Leave pictures that are no longer listed for a day before deleting them, for games that are loading them right then.

## Doing it by itself

`update_feed.py` can collect the posts through Facebook's API. It needs the page's key as the repository secret `FB_PAGE_TOKEN`,
never in a file. Then press Actions > Projector > Run workflow, or put a `schedule` back in `.github/workflows/projector.yml`.
