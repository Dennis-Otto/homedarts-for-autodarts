### Fixed

- **The check of the playground no longer calls a text cut off that is pressed into its place.** In an SVG, `textLength` makes a long name narrower, but Chrome and Firefox tell the width that it had before. The check now asks the text itself.
