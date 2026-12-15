.PHONY: all clean
all:
	latexmk -pdf -interaction=nonstopmode -halt-on-error paper.tex
clean:
	latexmk -c paper.tex
