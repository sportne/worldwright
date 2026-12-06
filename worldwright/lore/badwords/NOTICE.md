# Word lists for the bad-word filter

The other files in this folder are the language lists of the
[List of Dirty, Naughty, Obscene, and Otherwise Bad Words](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words)
(LDNOOBW), by Shutterstock and its contributors, at commit
`5faf2ba42d7b1c0977169ec3611df25a3c08eb13` (2020-07-13). They are licensed under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/),
whose text is in `LICENSE`, and are kept here unchanged. Each file is named for its language code.

The lists contain offensive words. Worldwright uses them only to reject generated names that
spell one (`worldwright/lore/offensive.py`, and the check in `tests/check_lore.py`). It uses an
entry only if it is spelled in the letters a–z once lowercased and stripped of accents, since
names are spelled in those letters; the lore file records how many entries of each list were
used. See [the Common tongue notes](../../../docs/common-tongue.md#bad-words).
