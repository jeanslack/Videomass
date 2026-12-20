
-----------------------------------------------------------------
!! NOTE REMOVE THIS FILE BEFORE BUILDING !!
This file is just a reminder; please move or remove it before building
the source or binary package.
-----------------------------------------------------------------

Packaging for Debian and derivatives
    - Make a Videomass debian source package from upstream source code.
    - Build a .deb file in your Debian or derivative OS.

Required dependencies for building:

    Python >= 3.11
    python3-pip
    python3-all
    python3-babel
    debhelper
    dh-python
    devscripts
    debmake
    pybuild-plugin-pyproject
    python3-hatchling

    ~# apt update && apt install python3-pip python3-all python3-babel debhelper dh-python devscripts debmake pybuild-plugin-pyproject python3-hatchling

- Download the upstream tarball as the `package-version.tar.gz` file.
- Untar to create many files under the package-version/ directory.
- debmake is invoked in the package-version/ directory:

    ~$ debmake -b:python3

- Files in the package-version/debian/ directory are manually adjusted, for
  instance edit debian/changelog file and replace UNRELEASED row with
  specified Debian release e.g. unstable, or Ubuntu release e.g. bionic,
  focal, etc, then save the changes to file.

- dpkg-buildpackage (usually from its wrapper debuild or pdebuild) is invoked
  in the package-version/ directory to make debian packages:

  - To generate a debian source package type:

      ~$ debuild -S (you could add the -sa option to digitally sign)
      or
      ~$ dpkg-buildpackage -S -sa

  - Instead, to make a .deb file (aka binary package) type:

      Verifica rapida prima della build, puoi controllare la sintassi del
      Makefile senza compilare nulla eseguendo nella root dei sorgenti:
          $ make -n -f debian/rules binary
      Se non restituisce errori di sintassi (missing separator), il file è
      pronto per dpkg-buildpackage.

      $ debuild -b (you could add the -sa option to digitally sign) Or $ dpkg-buildpackage (digitally sign by default)
          - Ispezionare o metadati reali generati da dh_python3:
              $ dpkg-deb -I ../*.deb
          - controllare usando lintian:
              $ lintian -EviIL +pedantic ../*amd64.changes


Resources:

    <https://wiki.debian.org/Packaging/SourcePackage> (debian source package)
    https://www.debian.org/doc/manuals/debmake-doc/ch04.en.html
    https://wiki.debian.org/SimplePackagingTutorial
    https://wiki.debian.org/CreatePackageFromPPA#Install_the_Debian_SDK
    https://wiki.debian.org/Python/LibraryStyleGuide

UPDATE 17/Dec/2026
appstreamcli validate xdg/io.github.jeanslack.videomass.appdata.xml
desktop-file-validate xdg/io.github.jeanslack.videomass.desktop
-----------------
USCAN
-----------------
uscan --report --verbose

uscan --report --verbose è un comando di sola lettura ("dry-run") che usa debian/watch per verificare se esiste una nuova versione upstream senza scaricare alcun file.

Quando si usa nel flusso

• Dopo debmake (per verificare che il debian/watch appena generato funzioni davvero).
• Prima di dch -v quando vuoi controllare se è uscita una nuova release di Videomass prima di aggiornare il pacchetto.

Cosa fa nello specifico

• --report: interroga l'URL configurato in debian/watch e confronta la versione locale (letta dalla prima riga di debian/changelog) con quella remota, senza scaricare il tarball e senza modificare nulla su disco.
• --verbose: stampa l'intero processo passo dopo passo (URL interrogato, espressioni regolari applicate, versioni trovate e nome del file .orig.tar.gz che verrebbe generato).

Sequenza completa per aggiornare a una nuova versione upstream

1. uscan --report --verbose: controlli se debian/watch trova correttamente la nuova release.
2. uscan (oppure gbp import-orig --uscan): scarichi effettivamente il nuovo archivio sorgente e aggiorni la cartella/repository.
3. dch -v <nuova_versione>-1: apri una nuova voce in debian/changelog con la versione appena scaricata.
4. dch -r: finalizzi data RFC-2822 e distribuzione prima di compilare con dpkg-buildpackage.
(Nota: se sei già nella cartella con i sorgenti dell'ultima versione appena uscita e stai preparando il primo pacchetto da zero, uscan --report --verbose serve solo come test di verifica del file debian/watch prima della build).
Se hai già lanciato uscan --report --verbose e vuoi incollare l'output qui, possiamo verificare insieme che la regex di debian/watch stia agganciando i tag nel modo giusto.

----------------------------------------------------------

sbuild -d unstable ../videomass_6.1.40-1.dsc
controllare link e symlink icone: dpkg-deb -c ../videomass_*.deb | grep -E 'hicolor|icons'


Differenza tra i due comandi

• debmake -b:python3 serve per inizializzare la struttura della cartella debian/ da zero (creando control, rules, copyright, watch e il primissimo changelog template).
• dch (debchange) serve esclusivamente a modificare e aggiornare un debian/changelog già esistente:
    • dch -r (o dch --release): si usa subito dopo aver creato/rifinito il pacchetto iniziale con debmake (o prima di compilare un rilascio) per sostituire UNRELEASED con la distribuzione target (es. unstable) e aggiornare automaticamente il timestamp nel formato RFC-2822 corretto.
    • dch -i (incrementa revisione Debian, es. da -1 a -2) oppure dch -v <nuova_versione>-1 (nuova release upstream): si usano nelle versioni successive del pacchetto, al posto di rilanciare debmake da capo (che sovrascriverebbe o sporcherebbe il lavoro già fatto in debian/).

    Flusso pratico in ordine cronologico

    1. Prima pacchettizzazione assoluta:
        1. Esegui debmake -b:python3 per generare lo scheletro di debian/.
        2. Modifichi i vari file (control, rules, links, changelog, ecc.).
        3. Esegui dch -r prima della build finale per finalizzare data, firma e distribuzione in debian/changelog.
        2. Aggiornamenti futuri (non usi più debmake):
            • Se modifichi solo il packaging Debian: esegui dch -i, scrivi le modifiche e poi dch -r.
            • Se esce una nuova versione upstream di Videomass: aggiorni i sorgenti e esegui dch -v <versione>-1 (o gbp dch se usi Git).
