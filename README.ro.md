<p align="center">
  <img src="https://raw.githubusercontent.com/TepesLucian/pensiinonstop/main/custom_components/pensiinonstop/brand/icon@2x.png" alt="Pictograma PensiiNonStop" width="160">
</p>

<h1 align="center">PensiiNonStop pentru Home Assistant</h1>

<p align="center">
  <a href="README.md">English</a> | <b>Română</b> | <a href="README.hu.md">Magyar</a>
</p>

<p align="center">
  Urmărește <b>pensia privată obligatorie (Pilonul II)</b>, administrată de Carpathia Pensii (<b>fostă Aegon Pensii</b>), direct în Home Assistant, folosind același cont ca pe <a href="https://www.pensiinonstop.ro/">pensiinonstop.ro</a>.
</p>

<p align="center">
  <a href="https://hacs.xyz/docs/faq/custom_repositories"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/pensiinonstop" alt="Versiune"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/pensiinonstop" alt="Licență: MIT"></a>
</p>

> **Erai client Aegon?** Aegon Pensii a devenit **Carpathia Pensii** după preluarea de către
> Vienna Insurance Group (VIG). Fondul (VITAL), contul tău și autentificarea pe
> pensiinonstop.ro au rămas aceleași, așa că integrarea funcționează și pentru foștii clienți
> Aegon.

- 📈 **Grafic cu tot istoricul contului**, de la deschiderea contului, nu doar de când ai
  instalat integrarea
- 💰 Valoarea contului, unitățile de fond deținute și valoarea unității de fond (VUAN), cu
  variația pe 1 zi / 30 de zile / 1 an / de la începutul anului
- 🧾 Contribuții: total brut, comisioane, câștig și randament %, plus ultima contribuție
- 🔒 Doar citire. Integrarea nu modifică nimic în contul tău.

> Integrare neoficială, fără legătură cu Carpathia Pensii, Aegon sau VIG. Valorile afișate sunt
> preluate din portal doar cu titlu informativ; verifică întotdeauna site-ul oficial înainte
> de a lua decizii financiare.

> 🤖 **Construit cu AI.** Acest proiect a fost scris cu [Claude](https://claude.ai) (Anthropic),
> sub îndrumare umană, și testat pe un cont real. Dacă preferi să nu folosești software
> realizat cu ajutorul AI, această integrare nu este pentru tine.

---

## Instalare

### HACS (recomandat)

[![Deschide Home Assistant și acest repository în HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=pensiinonstop&category=integration)

Apasă butonul de mai sus, apoi **Download** și **repornește Home Assistant**.

<details>
<summary>Fără buton</summary>

1. HACS → ⋮ → **Custom repositories** → adaugă `https://github.com/TepesLucian/pensiinonstop`, tip **Integration**.
2. Caută **PensiiNonStop**, descarc-o și repornește Home Assistant.

</details>

### Manual

Copiază folderul `custom_components/pensiinonstop` în `<config>/custom_components/` și
repornește Home Assistant.

Testată pe Home Assistant **2026.2** și **2026.10**; se încarcă și pe **2026.12**. Versiunile noi sunt verificate automat în fiecare zi (vezi [Verificări automate](#verificări-automate)).

## Configurare

[![Deschide Home Assistant și începe configurarea PensiiNonStop.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pensiinonstop)

Apasă butonul de mai sus (sau mergi la **Setări → Dispozitive și servicii → Adaugă
integrare → PensiiNonStop**) și introdu **utilizatorul** și **parola** de pe pensiinonstop.ro.

Dacă îți schimbi parola, Home Assistant afișează o notificare de **reautentificare**. Introdu
acolo parola nouă; nu trebuie să mai configurezi nimic altceva.

## Entități

Toți senzorii sunt grupați sub un singur dispozitiv, **Pensie Pilon II**:

| Senzor | Exemplu | Detalii |
|---|---|---|
| Valoarea contului | `25000.00 RON` | Atribute: `fund`, `units`, `vuan`, `date` |
| Valoare unitate fond (VUAN) | `40.123456 RON` | Atribute: `date`, `change_1d_pct`, `change_30d_pct`, `change_1y_pct`, `change_ytd_pct` |
| Data VUAN | `2026-01-15` | Ziua la care se referă VUAN-ul și valoarea contului |
| Unități de fond deținute | `623.076923` | Unitățile de fond (UF) din contul tău |
| Total contribuții brute | `RON` | Atribute: `net`, `fees`, `count`, `first_date` |
| Total comisioane | `RON` | Comisioanele de administrare reținute din contribuții |
| Câștig | `RON` | Valoarea contului − totalul contribuțiilor brute |
| Randament | `%` | Câștigul ca procent din totalul contribuțiilor brute |
| Ultima contribuție | `RON` | Suma brută. Atribute: `date`, `net`, `fee`, `vuan`, `units` |
| Data ultimei contribuții | dată | |

Datele se actualizează **o dată pe zi**; oricum, VUAN-ul fondului se publică o singură dată
pe zi lucrătoare. Dacă o actualizare eșuează (portal indisponibil, probleme de rețea), se
reîncearcă din oră în oră până reușește. Ca să actualizezi la o oră fixă, dezactivează
*Activează interogarea pentru actualizări* (*Enable polling for updates*) din **Opțiuni de
sistem** ale integrării și apelează `homeassistant.update_entity` pe oricare dintre senzori
dintr-o automatizare (toți senzorii și statisticile se actualizează împreună).

## Grafice 📈

La fiecare actualizare, integrarea scrie istoricul în **statisticile pe termen lung** ale
Home Assistant, așa că graficul arată imediat ani întregi de date:

| Statistică | Ce conține |
|---|---|
| `pensiinonstop:<id>_account_value` | Evoluția valorii contului (aceleași date ca graficul *Evoluția contului* din portal) |
| `pensiinonstop:<id>_contributions` | Contribuțiile brute cumulate |
| `pensiinonstop:<id>_vuan` | VUAN-ul zilnic al fondului tău |

`<id>` diferă de la o instalare la alta. Id-ul complet apare în atributul `statistic_id`
al senzorilor *Valoarea contului*, *Total contribuții brute* și *Valoare unitate fond*.

### Adaugă graficul în dashboard

Editează dashboard-ul → **Adaugă card** → **Grafic statistic** (*Statistics graph*) → alege
statisticile. Sau lipește acest YAML, înlocuind `<id>`:

```yaml
type: statistics-graph
title: Pensie Pilon II
chart_type: line
period: month
days_to_show: 5000
stat_types: [mean]
entities:
  - entity: pensiinonstop:<id>_account_value
    name: Valoarea contului
  - entity: pensiinonstop:<id>_contributions
    name: Contribuții
```

```yaml
type: statistics-graph
title: VUAN
chart_type: line
period: day
days_to_show: 365
stat_types: [mean]
entities:
  - pensiinonstop:<id>_vuan
```

Pe graficul cu valoarea contului și contribuțiile se vede cât din sold reprezintă câștig din
investiții.

## Securitate și confidențialitate 🔒

- Utilizatorul și parola sunt păstrate în configurația integrării din Home Assistant
  (`<config>/.storage/core.config_entries`), la fel ca la orice altă integrare Home Assistant.
  Home Assistant nu are un spațiu criptat pentru parole, așa că tratează acest folder și
  **backup-urile** ca date sensibile: activează criptarea backup-urilor și restricționează
  accesul la folderul de configurare.
- Datele de autentificare sunt trimise **doar** către `https://www.pensiinonstop.ro`, prin
  HTTPS, cu verificarea certificatului. Redirecționările nu sunt urmate automat.
- Câmpul de parolă este mascat, parola nu este afișată din nou în formular și **nu apare
  niciodată în loguri**, nici măcar la nivel debug. Testele verifică acest lucru.
- Cookie-ul de sesiune este ținut doar în memorie și nu este salvat pe disc.
- Fișierul de **diagnosticare** ascunde utilizatorul și parola și rotunjește soldul contului,
  ca să poată fi atașat în siguranță la raportarea unei probleme.
- Integrarea doar citește date. Nu trimite formulare și nu modifică setări în contul tău.

## Depanare 🛠️

| Problemă | Ce poți face |
|---|---|
| *Utilizator sau parolă greșită* | Verifică dacă te poți autentifica pe pensiinonstop.ro cu aceleași date. |
| *Portalul cere o acțiune în browser* | Autentifică-te o dată pe pensiinonstop.ro, acceptă sau finalizează ce ți se cere (termeni noi, schimbarea parolei…), apoi încearcă din nou. |
| Senzori indisponibili | Portalul poate fi indisponibil. Integrarea reîncearcă din oră în oră și scrie în log `Error fetching pensiinonstop data: …`, apoi `Fetching pensiinonstop data recovered` când funcționează din nou. |
| Notificare în **Reparații** (*Repairs*): *„PensiiNonStop nu mai poate citi portalul"* | Apare după 3 încercări eșuate la rând de a citi portalul, de obicei pentru că site-ul s-a schimbat. Verifică dacă există o actualizare a integrării sau [deschide un issue](https://github.com/TepesLucian/pensiinonstop/issues) și atașează fișierul de diagnosticare. Notificarea dispare singură când portalul poate fi citit din nou. |
| `Could not read … from /DetailPilon2; the portal layout may have changed` | Site-ul s-a schimbat. [Deschide un issue](https://github.com/TepesLucian/pensiinonstop/issues) și atașează fișierul de diagnosticare. |
| Lipsește graficul VUAN / atributele de variație % | Un avertisment în log explică motivul. Aceste funcții apar doar când seria publică VUAN corespunde VUAN-ului fondului tău. |

### Loguri de debug

**Setări → Dispozitive și servicii → PensiiNonStop → ⋮ → Activează logarea de debug**
(*Enable debug logging*), așteaptă o actualizare (sau reîncarcă integrarea), apoi
**Dezactivează logarea de debug** ca să descarci logul. Sau activeaz-o permanent în
`configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.pensiinonstop: debug
```

Logurile de debug arată fiecare cerere (adresa, statusul HTTP, dimensiunea, durata),
rezultatul autentificării, numărul de contribuții descărcate și statisticile importate. Nu
conțin niciodată parola sau cookie-ul de sesiune.

### Diagnosticare

**Setări → Dispozitive și servicii → PensiiNonStop → ⋮ → Descarcă diagnosticare**
(*Download diagnostics*). Fișierul arată ultima eroare, starea actualizărilor, dimensiunea și
intervalul de date și verificări de consistență. Datele de autentificare sunt ascunse.

## Cum funcționează

| Cerere | Folosită pentru |
|---|---|
| `POST /Account/LoginAjax` (`UserName`, `Password`) | Autentificare. Cookie-ul `anspusr` vine în mai multe headere `Set-Cookie`, care alternează ștergerea cu setarea valorii. Cookie jar-ul din aiohttp le tratează greșit, așa că clientul le aplică singur, în ordine, ca un browser. |
| `GET /DetailPilon2` | Fondul, unitățile deținute, VUAN-ul și data lui, valoarea contului |
| `POST /DetailPilon2/GetVuanGraphDataSource` | Istoricul valorii contului |
| `POST /DetailPilon2/GetAccountTransactionsPilon2?jtStartIndex=&jtPageSize=` | Contribuțiile (paginat) |
| `POST /home/GetVuanGraphDataSource` (public) | VUAN-ul zilnic al fondului |

Când sesiunea expiră, clientul se autentifică din nou automat. Statisticile se importă
incremental: la fiecare actualizare se reimportă ultimele 62 de zile, ca să fie preluate și
eventualele corecții din portal.

## Dezvoltare

```bash
uv venv -p 3.14 .venv
uv pip install --python .venv homeassistant pytest-homeassistant-custom-component
.venv/bin/python -m pytest            # rulează pe un portal fals local, fără rețea

# Verificare live a clientului real pe contul tău.
# Cere utilizatorul și parola (parola nu se afișează); nu se salvează nimic.
.venv/bin/python tools/verify.py
```

### Verificări automate

| Workflow | Când | Ce detectează |
|---|---|---|
| **Validate** | la fiecare push, PR și săptămânal | Validare HACS și hassfest, lint și testele pe cea mai nouă versiune Home Assistant suportată de framework-ul de teste |
| **Daily checks** | zilnic | `tools/canary.py` verifică dacă pensiinonstop.ro s-a schimbat (formularul și apelul de autentificare, existența endpoint-urilor private, datele publice VUAN se citesc corect și sunt recente); verifică și că **cea mai nouă** versiune Home Assistant încarcă integrarea |
| **Release** | la push-ul unui tag `v*` | verifică dacă tag-ul corespunde cu `version` din `manifest.json` și publică release-ul GitHub pe care HACS îl oferă ca actualizare |

Verificarea portalului folosește doar pagini publice și **nu se autentifică niciodată**, deci
nu are nevoie de date de autentificare. GitHub îți trimite un e-mail când o rulare programată
eșuează. În repository-urile publice, GitHub oprește workflow-urile programate după 60 de
zile fără commit-uri; le poți reactiva din tab-ul *Actions*.

`tools/verify.py` afișează toate valorile pe care le-ar arăta senzorii și face verificări de
consistență: unitățile din contribuții însumează unitățile deținute, brut − comision = net,
unități × VUAN = valoarea contului. Răspunsurile brute se salvează în `tools/out/` (ignorat
de git; conține date personale).

### Publicarea unei versiuni

Crește `version` în `custom_components/pensiinonstop/manifest.json`, fă commit, apoi
`git tag v0.2.0 && git push origin v0.2.0`. Workflow-ul *Release* publică release-ul.

## Licență

[MIT](LICENSE). Poți folosi, modifica și redistribui liber acest cod. Este oferit **„ca
atare", fără nicio garanție**; autorii nu răspund pentru niciun prejudiciu sau pierdere
rezultată din folosirea lui.
