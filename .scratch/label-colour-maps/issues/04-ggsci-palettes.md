# 04: ggsci palettes as cyclic colour maps

**Status:** ready-for-agent

**What to build:** A researcher colours a label overlay with a ggsci palette, such as `--cmap npg`, `--cmap lancet` or `--cmap d3_category20`. Copy the fixed-list families' hex values from py-ggsci v2.2.1 (MIT licence, https://github.com/nanxstats/py-ggsci, commit `fdef4c3969afc60fa67a887b72e4aec9249f2cab`, `src/ggsci/data.py`) into a module of their own. The module carries py-ggsci's MIT copyright notice and the pinned URL; do not copy from the GPL R package or add a dependency. The families are npg, aaas, nejm, lancet, jama, bmj, jco, ucscgb, d3, observable, primer, atlassian, igv, locuszoom, uchicago, cosmic, simpsons, futurama, rickandmorty, startrek, tron, frontiers and flatui. Leave out material, bs5, tw3, gsea, iterm and gephi. `family_variant` names always work; bare family names work for families with only one variant. Add the names to the help text and to the unknown-name error. See the spec.

**Blocked by:** 01 (Named cyclic colour maps).

- [ ] Every listed family and variant is present with the same colour counts as py-ggsci; a test checks the counts
- [ ] `npg` and `npg_nrc` give identical volumes; first colours match the published hex values
- [ ] A multi-variant family's bare name (such as `d3`) is an unknown name
- [ ] The module carries the MIT notice and the pinned source URL
- [ ] Help text and unknown-name error list the ggsci names; tests and ruff pass
