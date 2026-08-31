# ---------------------------------------------------------------------------
#  Build the paper.
#
#    make            build paper.pdf
#    make figures    regenerate vector figures from source
#    make clean      remove build artefacts (keeps paper.pdf)
#    make distclean  remove build artefacts and paper.pdf
#    make check      report undefined references and overfull boxes
# ---------------------------------------------------------------------------

MAIN    := paper
LATEXMK := latexmk
FIGDIR  := figures

.PHONY: all figures clean distclean check

all: $(MAIN).pdf

$(MAIN).pdf: $(MAIN).tex references.bib \
             $(wildcard sections/*.tex) \
             $(wildcard tables/*.tex) \
             $(wildcard $(FIGDIR)/*.pdf)
	$(LATEXMK) -pdf -interaction=nonstopmode $(MAIN).tex

figures:
	cd $(FIGDIR) && python3 make_figures.py

check: $(MAIN).pdf
	@echo "undefined : $$(grep -cE 'Warning.*(undefined|Citation)' $(MAIN).log)"
	@echo "overfull  : $$(grep -c 'Overfull' $(MAIN).log)"
	@echo "errors    : $$(grep -cE '^!' $(MAIN).log)"

clean:
	$(LATEXMK) -c $(MAIN).tex
	rm -f $(MAIN).bbl

distclean:
	$(LATEXMK) -C $(MAIN).tex
	rm -f $(MAIN).bbl
