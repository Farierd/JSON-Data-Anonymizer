DataMask 6
Paikallinen selainliittymä JSON- ja XLSX-pseudonymisointiin. Ei CDN-palveluita. Palvelin kuuntelee vain 127.0.0.1-osoitteessa satunnaisessa portissa.
Windows
Pura ZIP, avaa CMD kansiossa ja suorita:
```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
Jatkossa voit käyttää Kaynnista.bat-tiedostoa. Selain avautuu automaattisesti. Sulje palvelin Ctrl+C komentokehotteessa.
Käyttö
Valitse JSON tai XLSX, valitse automaattisesti löydetyt kentät ja anna tunnistesanat. Valitse tarvittaessa aiempi palautustiedosto. Suorita ja lataa sekä tulos että palautustiedosto. Palautusnäkymässä valitse tulos ja palautustiedosto, suorita ja lataa tulos. Teema muistetaan selaimessa saman osoitteen ja portin sisällä; satunnainen portti voi nollata valinnan käynnistysten välillä. Esikatselu näyttää tunnisteiden muodon, ei oikeaa aineistoa.
Rajoitukset ja turvallisuus
Palautustiedosto on salaamaton. Älä käytä oikeita henkilötietoja ennen organisaation hyväksyntää. Excelin ensimmäinen rivi on otsikkorivi; samannimiset sarakkeet käsitellään yhdessä. Kaavat, kommentit, metatiedot ja piilotetut tiedot eivät puhdistu automaattisesti. Päivämäärätyypit eivät ole tuettuja valituissa sarakkeissa. Palautus etsii tunnisteita kaikista arvoista; älä käytä tunnisteita muuhun tarkoitukseen. JSONin rakenne ja arvotyypit palautuvat, eivät alkuperäiset välilyönnit. JSON-XLSX-muunnos ei sisälly. Tiedostoraja 20 Mt, XLSX purettuna 100 Mt. Riippuvuuksien ajantasaista haavoittuvuustarkastusta ei tehty. Asennus tarvitsee pakettilähteen; käyttö ei tarvitse internetiä. Käytä testiaineistoa. Selaimen lataukset voivat tallentua oletuskansioon.