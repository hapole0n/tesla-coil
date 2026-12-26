[English](README.md) | Polski

# tesla-coil

![Po lewej zdjęcie naszej cewki ze świecącą świetlówką. Po prawej symulacja: napięcie rośnie, świetlówka się zbliża i zapala się jej połowa](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/tesla-coil/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/tesla-coil/actions/workflows/ci.yml)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-000080)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-008080)

W czerwcu 2025 nawinęliśmy w cztery osoby, w kole studenckim, miniaturową cewkę Tesli: około 400 zwojów drutu miedzianego, jeden tranzystor 2N2222 i jeden rezystor 22 kOhm. Zapaliła świetlówkę, która nie była do niczego podłączona. Jedynym dowodem jest [zdjęcie](docs/diary/2025-06-03_tube_glows.jpg), nie mam żadnych pomiarów z tamtego dnia.

To repozytorium oblicza, co się działo w tym układzie. Przy zasilaniu 5 V symulowana cewka o wymiarach ze środka możliwego zakresu wzbudza się sama, po 17 us osiąga 90 % napięcia, a potem drga z częstotliwością 3,2 MHz i ma na górnym końcu 4,4 kV.

**Co wiadomo, a czego nie.** Znane są liczba zwojów, tranzystor i rezystor. Nie mam zapisanych wymiarów, liczby zwojów uzwojenia pierwotnego ani napięcia zasilania. Wymiary są oszacowane z dwóch zdjęć (średnica od 25 do 40 mm, długość od 110 do 190 mm), a dla uzwojenia pierwotnego założone jest od 2 do 5 zwojów, dla zasilania od 4 do 6 V. Symulacja objęła 150 cewek rozrzuconych po całych tych zakresach. Wzbudzają się wszystkie. Dziewięć na dziesięć mieści się w tych granicach:

| Symulacja, od 5 do 95 % cewek | Najmniej | Środek | Najwięcej |
|---|---:|---:|---:|
| częstotliwość | 2,6 MHz | 3,2 MHz | 4,2 MHz |
| napięcie na górnym końcu | 2,6 kV | 4,0 kV | 5,9 kV |
| ciepło w tranzystorze | 0,9 W | 1,6 W | 3,3 W |

![Trzech z nas w czerwcu 2025 z dwiema cewkami, płytką stykową i świetlówkami](docs/diary/2025-06-03_coils_and_lamps.jpg)

Trzech z naszej czwórki z dwiema cewkami, układem na płytce stykowej i lampami. Większej cewki na tekturowej rurze tutaj nie obliczam.

## Dlaczego wzbudza się sama

![Schemat z ruchem prądu i oscyloskop: start, a potem dwa okresy w zwolnionym tempie](docs/assets/start.webp)

Przez rezystor płynie mały prąd do bazy, więc tranzystor trochę przewodzi. Każde zakłócenie rozkołysze uzwojenie wtórne. Jego dolny koniec jest połączony z bazą, dlatego prąd tego uzwojenia sam przełącza tranzystor, a tranzystor w odpowiednim momencie zasila uzwojenie pierwotne.

Tabela pokazuje, jak szybko rośnie małe zakłócenie, gdy układ jest zlinearyzowany wokół punktu pracy:

| Układ | Wzrost na us | Wynik pełnej symulacji |
|---|---:|---|
| tak jak zbudowany | 5,0 | 4,4 kV |
| 220 kOhm zamiast 22 kOhm | 3,5 | 4,4 kV |
| uzwojenie pierwotne podłączone odwrotnie | -3,8 | drgania zanikają |
| bez rezystora | -0,03 | drgania zanikają |

Wartość rezystora ma więc małe znaczenie, ale bez niego układ nie rusza. Jeśli taka cewka nie działa, najpierw warto zamienić końce uzwojenia pierwotnego.

## Jak daleko sięgnęło światło

![Zdjęcie obrócone tak, że świetlówka leży poziomo, jasność wzdłuż niej i obliczone pole](docs/assets/glow.png)

Jeden pomiar da się odczytać ze zdjęcia. Świetlówka dotyka góry cewki i świeci tylko jej bliższa część. Jasność odczytana wzdłuż osi pokazuje, że światło kończy się po 38 do 49 % długości. Świetlówki o średnicy 26 mm sprzedaje się w długościach 438 i 590 mm, a nie wiem, którą mieliśmy, więc świecąca część ma od 17 do 29 cm. Na zdjęciu druga dłoń jest przy świetlówce tuż przed miejscem, w którym kończy się światło. Przy tej częstotliwości ciało odprowadza prąd do ziemi, więc dłoń mogła skrócić albo przesunąć świecącą część. Nie umiem rozdzielić tych dwóch wpływów.

W tej odległości obliczone pole bez świetlówki wynosi od 0,9 do 2,7 kV/m. W filmach granicą światła jest wartość środkowa, 1,5 kV/m (złota linia). Zgaszona świetlówka potrzebuje prawdopodobnie silniejszego pola, żeby się zapalić, niż zapalona, żeby świecić dalej. Tej wartości nie znam. Jeśli pole musi być trzy razy silniejsze, świetlówkę trzeba zbliżyć na 12 cm, a jeśli dziesięć razy, na 6 cm.

## Co zmieniłaby metalowa kula na górze

![Dwie cewki obok siebie, bez kuli i z kulą 8 cm: z kulą światło sięga dalej](docs/assets/ball.webp)

Cewki Tesli mają zwykle na górze metalową kulę albo pierścień. Nasza nie miała. W symulacji kula nie zmienia napięcia, zmienia za to pozostałe wartości:

| | jak zbudowana | kula 4 cm | kula 8 cm |
|---|---:|---:|---:|
| napięcie | 4,4 kV | 4,4 kV | 4,4 kV |
| częstotliwość | 3,23 MHz | 2,80 MHz | 2,20 MHz |
| zasięg światła nad cewką | od 17 do 29 cm | od 18 do 32 cm | od 22 do 41 cm |
| najsilniejsze pole przy metalu | 0,31 kV/mm | 0,20 kV/mm | 0,12 kV/mm |
| moc z zasilacza | 3,5 W | 3,9 W | 5,0 W |

Przy tym samym napięciu pole wokół większego kawałka metalu maleje wolniej. Gdyby o końcu światła decydowało samo pole, kula 8 cm przesunęłaby to miejsce o 33 do 43 % dalej.

## Jak mocno grzeje się tranzystor

![Napięcie na górnym końcu i ciepło w tranzystorze dla zasilania od 2 do 12 V](docs/assets/heat.png)

Przy 5 V w tranzystorze wydziela się według modelu 1,9 W. 2N2222 w plastikowej obudowie bez radiatora może oddawać 0,625 W, więc może pracować tylko przez krótkie chwile. Przy 2 V wydziela się 0,33 W, czyli mniej niż wynosi granica, a na górze jest 2,1 kV. Gdy tranzystor się wyłącza, energia pozostała w uzwojeniu pierwotnym podnosi napięcie kolektora do 76 V. Złącze kolektor-baza się wtedy przebija i 56 % ciepła powstaje, gdy na kolektorze jest ponad 70 V. Karty katalogowe gwarantują 30 V dla 2N2222 i 40 V dla 2N2222A (kolektor-emiter, baza rozwarta), więc prawdziwy tranzystor może się przebić wcześniej. Przy przebiciu od 40 V zamiast 75 V model nadal daje 3,9 kV i 1,7 W.

## Czy obliczenia się zgadzają

![Ten sam układ obliczony tym programem i w ngspice, krzywe leżą na sobie](docs/assets/ngspice.png)

Model tranzystora (Gummel-Poon, z ładunkami i przebiciem obu złącz) i całkowanie równań (TR-BDF2 z metodą Newtona, 400 kroków na okres, skompilowane przez numba) są częścią tego repozytorium. ngspice liczy ten sam układ niezależnie. Przez pierwsze 8 us napięcia na górnym końcu różnią się o 0,24 % wartości szczytowej (średnia kwadratowa). Po 30 us amplitudy wynoszą 4372 i 4371 V, a częstotliwości 3,231 i 3,231 MHz. Porównanie powtarza polecenie `slayer spice`.

W ten sposób sprawdzone jest rozwiązanie równań. Nie wynika z tego, że nasza cewka miała takie wymiary.

```mermaid
flowchart LR
    P[dwa zdjęcia] -->|wymiary z zakresem| C[coil.py: L, C, sprzężenie, rezystancja]
    C --> T[circuit.py: tranzystor i cewki w czasie]
    C --> F[field.py: pole dla 1 V]
    T -->|napięcie na górnym końcu| E[pole wokół cewki]
    F --> E
    P -->|gdzie kończy się światło| E
    E --> G[gdzie świeci świetlówka]
```

Indukcyjność liczę na trzy sposoby: dokładny wzór dla warstwy prądu daje 0,987 mH, wzór Wheelera 0,981 mH, suma po wszystkich parach zwojów 0,980 mH. Pojemność własna z tabeli Medhursta to 2,51 pF. Mapa pola daje 2,07 pF, gdy napięcie rośnie równomiernie wzdłuż drutu, i 2,79 pF dla ćwiartki sinusoidy.

## Silnik przed cewką

![Nasza czwórka w maju 2025 z silnikiem bezszczotkowym ze śrub i drutu miedzianego](docs/diary/2025-05-30_brushless_motor.jpg)

Drut pochodził z wcześniejszego projektu. W maju 2025 zbudowaliśmy ze śrub mały silnik bezszczotkowy. Nie przetrwał podróży w plecaku, a z jego drutu powstała cewka.

![Symulowany silnik z sześcioma śrubami: cewki się przełączają, pole obraca się przed magnesami, obok prądy i moment na oscyloskopie](docs/assets/motor.gif)

Pakiet `bldc` symuluje silnik tego rodzaju z komutacją sześciokrokową. Wszystkie jego parametry są założone, bo nie mam danych naszego silnika, więc ta część pokazuje samą zasadę. Przy 5 V bez obciążenia osiąga 5720 obr/min, a 90 % tej prędkości po 0,22 s. Moment spada na chwilę wtedy, gdy prąd przechodzi z jednej fazy do następnej.

## Co poszło źle i co zmieniłem

| Gdzie | Błąd | Teraz |
|---|---|---|
| silnik, 2025 | rozpadł się w plecaku | drut trafił do cewki |
| cewka, 2025 | brak zapisanych wymiarów, napięć i przebiegów | zakresy ze zdjęć, 150 symulowanych cewek |
| kula na górze | pierwsza wersja dodawała pojemność wolnej kuli, 4,5 pF dla 8 cm, a uzwojenie ją zasłania | mapa pola daje 2,9 pF |
| model tranzystora | bez przebicia złącza kolektor-baza kolektor dochodził do 222 V przy zasilaniu 9 V | oba złącza się przebijają, na kolektorze jest najwyżej 76 V |
| metoda Newtona | ograniczenie kroku było po przełączeniu za małe i obliczenia się zatrzymywały | ograniczenie działa od kolana charakterystyki, pochodne sprawdza test |
| film z silnikiem | magnesy były narysowane o 45 stopni za daleko, dokładnie tam, gdzie moment jest zerowy | kąt wynika z napięcia indukowanego |

## Uruchomienie

```bash
git clone https://github.com/hapole0n/tesla-coil
cd tesla-coil
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test,plots]"
slayer coil --diameter 32 --length 150 --turns 400 --supply 5
slayer start
slayer ball
pytest
```

Pierwsze uruchomienie trwa kilka sekund dłużej, bo numba kompiluje obliczenia. `slayer results` liczy wszystkie wartości z tej strony i zapisuje je w [results.json](results.json). Jeśli jest zainstalowany ngspice (`apt install ngspice`, `brew install ngspice`), testy porównują z nim wyniki, a bez niego pomijają ten jeden test. Obrazy rysuje `python tools/films.py`, a filmy są też w [wydaniu](https://github.com/hapole0n/tesla-coil/releases/tag/v1.0.0) jako mp4. Notatnik [notebooks/coil.ipynb](notebooks/coil.ipynb) przechodzi przez obliczenia krok po kroku.

```python
from slayer import Circuit, Coil, simulate

run = simulate(Circuit(Coil(d=0.032, length=0.15, n=400), vcc=5.0), 40e-6)
end = run.last(8e-6)
print(run.frequency(end), run.peak(end), run.power(end))
```

## Struktura

```text
src/slayer   coil (wzory), circuit (tranzystor, całkowanie), field (mapa), photo, spice, experiments, cli
src/bldc     silnik sześciokrokowy
tests        36 testów: tabele, bilans energii, wartości własne, pochodne, ngspice, pole kuli i pierścieni, zdjęcie, silnik
data         jedno obliczenie z ngspice, do wykresu
docs/diary   zdjęcia z 2025 roku i notatka z budowy
tools        filmy i wykresy
```

## Bezpieczeństwo

Zasilaliśmy układ napięciem kilku woltów i nic z tego projektu nie nadaje się do podłączenia do sieci. Na górnym końcu jest kilka kilowoltów przy kilku megahercach. Iskra parzy skórę, nawet jeśli nie czuć jej jak zwykłego porażenia. Telefony, rozruszniki serca i aparaty słuchowe trzeba trzymać z daleka. Tranzystor nagrzewa się tak, że można się oparzyć.

## Ograniczenia

- Model cewki ma jeden rezonans. Prawdziwe uzwojenie ma ich więcej, a ludzie i stoły w pobliżu je przesuwają.
- Parametry tranzystora to typowe, zaokrąglone wartości dla 2N2222. Karty katalogowe dopuszczają od 0,6 do 1 A, zależnie od producenta, a model dochodzi prawie do 2 A. W tym zakresie jest ekstrapolacją.
- Zapalonej świetlówki i dwóch dłoni przy niej nie ma w modelu. Świecący gaz przewodzi i zmienia pole, więc 1,5 kV/m opisuje koniec światła na naszym zdjęciu i nie jest stałą lampy.
- W mapie pola nie ma przewodów, płytki ani ludzi, jest tylko cewka nad uziemioną podłogą.

## O projekcie

Projekt koła studenckiego, maj i czerwiec 2025, Politechnika Lubelska. Zespół: Oleh Kropyva, Dmytro Verheles, Anton Honchar, Denys Kril. Symulacja, testy i filmy powstały w grudniu 2026.

Zdjęcia w `docs/diary/` trafiły do gita w grudniu 2026. Ich commity mają datę dnia, w którym wysłano zdjęcie mailem, i godzinę 12:00, bo prawdziwej godziny nie znamy. Wszystko inne ma datę dnia, w którym powstało. Notatka z budowy jest w pliku [docs/diary/README.md](docs/diary/README.md).

Kod jest na [licencji MIT](LICENSE). Na zdjęciach jest nasza czwórka i licencja ich nie obejmuje.

Oleh Kropyva, mail@kropyva.com
