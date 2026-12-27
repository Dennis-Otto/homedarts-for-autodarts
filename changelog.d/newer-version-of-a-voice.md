### Bug fixes

- ***Look for a newer version* never leads to another voice, nor to an earlier one.** Where somebody shares several voices on one page on GitHub, HomeDarts showed the newest of them all, whichever voice you had. It now finds the next version of yours, also behind a release that is broken or gone, and asks GitHub ten times at most. If it finds none, it says so right where you see it, on a phone too, and no longer claims that yours is the newest.
- **A voice whose release has a tag with a slash, such as `kim/1`, has a page of its own as well,** so its next version is found.
- **The Dutch settings suggest a voice of Piper that people understand.** They named *mls* as the example, whose short calls such as "180!" are no words. They now name *pim*.
- **Four free voices of Piper say every number clearly.** Each said one or two of them badly: *ljspeech* 40 and 60, *cori* 12 and 105, for which it took up to four seconds, *davefx* 2 and 8, and *thorsten_emotional* 5 and 10. HomeDarts now writes these for them in a way that they say well. A voice that you have recorded at home gets the better sounds by itself.

### Features

- **Two more free voices of Piper can be shared with their sounds:** *pim* and *ronnie*, both Dutch.
