# doxtr-html-layout-hslu

Swiss academic HTML5 layout for Sphinx and Doxtr implementing **Hochschule Luzern (HSLU)** formal design across **light and dark editions**, with:

- Restrained Swiss editorial typography (`Liberation Serif` body, `Liberation Sans` headings/UI, `IBM Plex Mono` code).
- Department profile badge (`Wirtschaft · Eulenskript 2023`, `T&A`, `Informatik`, `Soziale Arbeit`, `Design Film Kunst`, `Musik`).
- Default HSLU logo with full `html_logo` / `logo_light` / `logo_dark` override support and `doxtr_theme_hslu_show_logo = False` suppression.
- Configurable header badge via `html_theme_options = {"doxtr_theme_hslu_show_badge": True}` (default `True`).
- Smart client-side search (`/`), light/dark toggle (`t`), split navigation, lightbox, and `@media print` A4 stylesheet.
- Styled Deckblatt/Titelblatt, Eidesstattliche/Redlichkeitserklärung, Interviewverzeichnis, Abkürzungsverzeichnis, Quelle/In Anlehnung an, and hanging-indent bibliography.
