all: commit

commit:
	./twqt src/ -o src/style.qss
	cat .github/workflows/build.yml
