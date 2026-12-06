<p align="center">
  <img src="https://raw.githubusercontent.com/TepesLucian/pensiinonstop/main/custom_components/pensiinonstop/brand/icon@2x.png" alt="PensiiNonStop ikon" width="160">
</p>

<h1 align="center">PensiiNonStop Home Assistanthez</h1>

<p align="center">
  <a href="README.md">English</a> | <a href="README.ro.md">Română</a> | <b>Magyar</b>
</p>

<p align="center">
  Kövesd a romániai <b>kötelező magánnyugdíjadat (II. pillér)</b>, amelyet a Carpathia Pensii (<b>korábban Aegon Pensii</b>) kezel, közvetlenül a Home Assistantben, ugyanazzal a fiókkal, mint a <a href="https://www.pensiinonstop.ro/">pensiinonstop.ro</a> oldalon.
</p>

<p align="center">
  <a href="https://hacs.xyz/docs/faq/custom_repositories"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml"><img src="https://github.com/TepesLucian/pensiinonstop/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/TepesLucian/pensiinonstop/releases"><img src="https://img.shields.io/github/v/release/TepesLucian/pensiinonstop" alt="Verzió"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/TepesLucian/pensiinonstop" alt="Licenc: MIT"></a>
</p>

> **Aegon-ügyfél voltál?** Az Aegon Pensii a Vienna Insurance Group (VIG) általi felvásárlás
> után **Carpathia Pensii** lett. Az alap (VITAL), a számlád és a pensiinonstop.ro
> bejelentkezés ugyanaz maradt, így az integráció a korábbi Aegon-ügyfeleknek is működik.

- 📈 **A számla teljes története grafikonon**, a számla megnyitásától kezdve, nem csak az
  integráció telepítése óta
- 💰 Számla értéke, birtokolt befektetési egységek és az egység értéke (VUAN), 1 napos /
  30 napos / 1 éves / év eleje óta számolt változással
- 🧾 Befizetések: bruttó összeg, díjak, nyereség és hozam %, valamint az utolsó befizetés
- 🔒 Csak olvasás. Az integráció semmit nem módosít a számládon.

> Nem hivatalos integráció, nem kapcsolódik a Carpathia Pensiihez, az Aegonhoz vagy a VIG-hez.
> A megjelenített értékek a portálról származnak, kizárólag tájékoztató jelleggel; pénzügyi
> döntések előtt mindig ellenőrizd a hivatalos oldalt.

> 🤖 **MI segítségével készült.** Ezt a projektet [Claude](https://claude.ai) (Anthropic)
> segítségével írták, emberi irányítás mellett, és valódi számlán tesztelték. Ha nem
> szeretnél MI segítségével készült szoftvert használni, ez az integráció nem neked szól.

---

## Telepítés

### HACS (ajánlott)

[![Nyisd meg a Home Assistantet és ezt a repositoryt a HACS-ben.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=TepesLucian&repository=pensiinonstop&category=integration)

Kattints a fenti gombra, majd a **Download** gombra, és **indítsd újra a Home Assistantet**.

<details>
<summary>Gomb nélkül</summary>

1. HACS → ⋮ → **Custom repositories** → add hozzá a `https://github.com/TepesLucian/pensiinonstop` címet, típus: **Integration**.
2. Keresd meg a **PensiiNonStop** integrációt, töltsd le, és indítsd újra a Home Assistantet.

</details>

### Kézi telepítés

Másold a `custom_components/pensiinonstop` mappát a `<config>/custom_components/` mappába, és
indítsd újra a Home Assistantet.

Tesztelve a Home Assistant **2026.2** és **2026.10** verzióján; a **2026.12** verzión is
betöltődik. Az újabb verziókat naponta automatikusan ellenőrizzük (lásd [Automatikus ellenőrzések](#automatikus-ellenőrzések)).

## Beállítás

[![Nyisd meg a Home Assistantet és kezdd el a PensiiNonStop beállítását.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=pensiinonstop)

Kattints a fenti gombra (vagy menj a **Beállítások → Eszközök és szolgáltatások → Integráció
hozzáadása → PensiiNonStop** menüpontra), és add meg a pensiinonstop.ro **felhasználóneved**
és **jelszavad**.

Ha később megváltozik a jelszavad, a Home Assistant **újrahitelesítési** értesítést jelenít
meg. Ott add meg az új jelszót; mást nem kell újra beállítani.

## Entitások

Minden érzékelő egyetlen eszköz alatt található, **Pensie Pilon II** néven:

| Érzékelő | Példa | Megjegyzés |
|---|---|---|
| Számla értéke | `25000.00 RON` | Attribútumok: `fund`, `units`, `vuan`, `date` |
| Befektetési egység értéke (VUAN) | `40.123456 RON` | Attribútumok: `date`, `change_1d_pct`, `change_30d_pct`, `change_1y_pct`, `change_ytd_pct` |
| VUAN dátuma | `2026-01-15` | Az a nap, amelyre a VUAN és a számla értéke vonatkozik |
| Birtokolt befektetési egységek | `623.076923` | A számládon lévő befektetési egységek (UF) |
| Összes bruttó befizetés | `RON` | Bruttó összeg. Attribútumok: `net`, `fees`, `count`, `first_date` |
| Összes díj | `RON` | A befizetésekből levont kezelési díjak |
| Nyereség | `RON` | Számla értéke − összes bruttó befizetés |
| Hozam | `%` | A nyereség az összes bruttó befizetés százalékában |
| Utolsó befizetés | `RON` | Bruttó. Attribútumok: `date`, `net`, `fee`, `vuan`, `units` |
| Utolsó befizetés dátuma | dátum | |

Az adatok **naponta egyszer** frissülnek; az alap VUAN-ja amúgy is csak munkanaponként
egyszer jelenik meg. Ha egy frissítés nem sikerül (a portál nem elérhető, hálózati hiba),
óránként újrapróbálja, amíg sikerül. Ha egy adott időpontban szeretnéd frissíteni, kapcsold
ki az *Enable polling for updates* (*Frissítések lekérdezésének engedélyezése*) opciót az
integráció **Rendszerbeállításaiban**, és egy automatizálásból hívd meg a
`homeassistant.update_entity` szolgáltatást bármelyik érzékelőjére (minden érzékelő és
statisztika együtt frissül).

## Grafikonok 📈

Az integráció minden frissítéskor beírja a történetet a Home Assistant **hosszú távú
statisztikáiba**, így a grafikon azonnal évekre visszamenőleg mutatja az adatokat:

| Statisztika | Mit tartalmaz |
|---|---|
| `pensiinonstop:<id>_account_value` | A számla értékének alakulása (ugyanazok az adatok, mint a portál *Evoluția contului* grafikonján) |
| `pensiinonstop:<id>_contributions` | Halmozott bruttó befizetések |
| `pensiinonstop:<id>_vuan` | Az alapod napi VUAN-ja |

Az `<id>` telepítésenként eltér. A teljes azonosító a *Számla értéke*, az *Összes bruttó
befizetés* és a *Befektetési egység értéke* érzékelők `statistic_id` attribútumában található.

### Grafikon hozzáadása az irányítópulthoz

Irányítópult szerkesztése → **Kártya hozzáadása** → **Statisztikai grafikon** (*Statistics
graph*) → válaszd ki a statisztikákat. Vagy illeszd be ezt a YAML-t, az `<id>` helyére
írva a sajátodat:

```yaml
type: statistics-graph
title: Pensie Pilon II
chart_type: line
period: month
days_to_show: 5000
stat_types: [mean]
entities:
  - entity: pensiinonstop:<id>_account_value
    name: Számla értéke
  - entity: pensiinonstop:<id>_contributions
    name: Befizetések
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

Ha a számla értékét a befizetésekkel együtt ábrázolod, látszik, hogy az egyenleg mekkora
része befektetési nyereség.

## Biztonság és adatvédelem 🔒

- A felhasználóneved és jelszavad a Home Assistant integrációs konfigurációjában tárolódik
  (`<config>/.storage/core.config_entries`), ugyanúgy, ahogy minden Home Assistant integráció
  tárolja a hitelesítő adatokat. A Home Assistantnek nincs titkosított jelszótára, ezért kezeld
  ezt a mappát és a **biztonsági mentéseket** érzékeny adatként: kapcsold be a mentések
  titkosítását, és korlátozd a hozzáférést a konfigurációs mappához.
- A hitelesítő adatok **kizárólag** a `https://www.pensiinonstop.ro` címre kerülnek, HTTPS-en,
  tanúsítvány-ellenőrzéssel. Az átirányításokat soha nem követi automatikusan.
- A jelszómező maszkolt, a jelszó soha nem jelenik meg újra az űrlapon, és **soha nem kerül a
  naplókba**, még debug szinten sem. Ezt tesztek ellenőrzik.
- A munkamenet-süti csak a memóriában él, soha nem mentődik lemezre.
- A **diagnosztikai** letöltésből a felhasználónév és a jelszó ki van takarva, a számla
  egyenlege pedig kerekítve van, így a fájl biztonságosan csatolható egy hibajelentéshez.
- Az integráció csak olvas. Soha nem küld be űrlapokat, és nem módosít beállításokat a
  számládon.

## Hibaelhárítás 🛠️

| Tünet | Teendő |
|---|---|
| *Hibás felhasználónév vagy jelszó* | Ellenőrizd, hogy be tudsz-e jelentkezni a pensiinonstop.ro oldalon ugyanezekkel az adatokkal. |
| *A portál egy műveletet kér a böngészőben* | Jelentkezz be egyszer a pensiinonstop.ro oldalon, fogadd el vagy végezd el, amit kér (új feltételek, jelszócsere…), majd próbáld újra. |
| Az érzékelők nem érhetők el | Lehet, hogy a portál nem elérhető. Az integráció óránként újrapróbálja, és a naplóba írja: `Error fetching pensiinonstop data: …`, majd `Fetching pensiinonstop data recovered`, amint újra működik. |
| **Javítások** (*Repairs*) értesítés: *„A PensiiNonStop már nem tudja olvasni a portált"* | Egymás után 3 sikertelen olvasási kísérlet után jelenik meg, ami általában azt jelenti, hogy a weboldal megváltozott. Nézd meg, van-e frissítés az integrációhoz, vagy [nyiss egy issue-t](https://github.com/TepesLucian/pensiinonstop/issues), és csatold a diagnosztikai fájlt. Az értesítés magától eltűnik, amint a portál újra olvasható. |
| `Could not read … from /DetailPilon2; the portal layout may have changed` | A weboldal megváltozott. [Nyiss egy issue-t](https://github.com/TepesLucian/pensiinonstop/issues), és csatold a diagnosztikai fájlt. |
| Nincs VUAN-grafikon / nincsenek változás % attribútumok | Egy figyelmeztetés a naplóban elmagyarázza az okát. Ezek a funkciók csak akkor jelennek meg, ha a nyilvános VUAN-sorozat egyezik az alapod VUAN-jával. |

### Debug naplók

**Beállítások → Eszközök és szolgáltatások → PensiiNonStop → ⋮ → Debug naplózás
engedélyezése** (*Enable debug logging*), várj egy frissítést (vagy töltsd újra az
integrációt), majd a **Debug naplózás letiltása** gombbal töltsd le a naplót. Vagy állítsd be
véglegesen a `configuration.yaml` fájlban:

```yaml
logger:
  logs:
    custom_components.pensiinonstop: debug
```

A debug naplók minden kérést mutatnak (útvonal, HTTP-státusz, méret, időtartam), a
bejelentkezés eredményét, a letöltött befizetések számát és az importált statisztikákat.
Soha nem tartalmazzák a jelszavadat vagy a munkamenet-sütit.

### Diagnosztika

**Beállítások → Eszközök és szolgáltatások → PensiiNonStop → ⋮ → Diagnosztika letöltése**
(*Download diagnostics*). A fájl mutatja az utolsó hibát, a frissítések állapotát, az adatok
méretét és időtartományát, valamint konzisztencia-ellenőrzéseket. A hitelesítő adatok ki
vannak takarva.

## Hogyan működik

| Kérés | Mire szolgál |
|---|---|
| `POST /Account/LoginAjax` (`UserName`, `Password`) | Bejelentkezés. Az `anspusr` hitelesítési süti több, felváltva törlő és beállító `Set-Cookie` fejlécben érkezik, amelyeket az aiohttp sütitára hibásan kezel, ezért a kliens maga alkalmazza őket sorrendben, ahogy egy böngésző. |
| `GET /DetailPilon2` | Alap, birtokolt egységek, VUAN és dátuma, számla értéke |
| `POST /DetailPilon2/GetVuanGraphDataSource` | A számla értékének története |
| `POST /DetailPilon2/GetAccountTransactionsPilon2?jtStartIndex=&jtPageSize=` | Befizetések (lapozva) |
| `POST /home/GetVuanGraphDataSource` (nyilvános) | Az alap napi VUAN-ja |

Ha a munkamenet lejár, a kliens automatikusan újra bejelentkezik. A statisztikák importálása
növekményes: minden frissítéskor az utolsó 62 nap újra importálódik, így a portálon végzett
javítások is átkerülnek.

## Fejlesztés

```bash
uv venv -p 3.14 .venv
uv pip install --python .venv homeassistant pytest-homeassistant-custom-component
.venv/bin/python -m pytest            # helyi, hamis portálon fut, hálózat nélkül

# A valódi kliens élő ellenőrzése a saját számládon.
# Bekéri a felhasználónevet és a jelszót (rejtett bevitel); semmit nem tárol.
.venv/bin/python tools/verify.py
```

### Automatikus ellenőrzések

| Workflow | Mikor | Mit szűr ki |
|---|---|---|
| **Validate** | minden push, PR és hetente | HACS- és hassfest-validálás, lint és a tesztek a tesztkeretrendszer által támogatott legújabb Home Assistanten |
| **Daily checks** | naponta | A `tools/canary.py` ellenőrzi, hogy a pensiinonstop.ro nem változott-e meg (bejelentkezési űrlap és hívás, a privát végpontok léteznek, a nyilvános VUAN-adatok olvashatók és frissek); azt is ellenőrzi, hogy a **legújabb** Home Assistant verzió betölti-e az integrációt |
| **Release** | `v*` tag pusholásakor | ellenőrzi, hogy a tag egyezik-e a `manifest.json` `version` mezőjével, és közzéteszi a GitHub release-t, amelyet a HACS frissítésként kínál |

A portálellenőrzés csak nyilvános oldalakat használ, és **soha nem jelentkezik be**, így nincs
szüksége hitelesítő adatokra. A GitHub e-mailt küld, ha egy ütemezett futás sikertelen.
Nyilvános repositorykban a GitHub 60 nap commit nélküli időszak után szünetelteti az ütemezett
workflow-kat; ilyenkor az *Actions* fülön újra engedélyezheted őket.

A `tools/verify.py` kiírja az érzékelők összes értékét, és konzisztencia-ellenőrzéseket
futtat: a befizetésekből származó egységek összege megegyezik a birtokolt egységekkel,
bruttó − díj = nettó, egységek × VUAN = számla értéke. A nyers válaszok a `tools/out/`
mappába kerülnek (a git figyelmen kívül hagyja; személyes adatokat tartalmaz).

### Kiadás

Növeld a `version` értékét a `custom_components/pensiinonstop/manifest.json` fájlban, commitold,
majd futtasd: `git tag v0.2.0 && git push origin v0.2.0`. A *Release* workflow közzéteszi a
kiadást.

## Licenc

[MIT](LICENSE). Szabadon használhatod, módosíthatod és terjesztheted ezt a kódot. **„Ahogy
van", mindenféle garancia nélkül** biztosított; a szerzők nem felelnek a használatából eredő
semmilyen kárért vagy veszteségért.
