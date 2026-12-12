# SHMÚ Meteogram pre Home Assistant

Neoficiálna integrácia, ktorá do Home Assistantu prinesie grafy predpovede počasia
(meteogramy) Slovenského hydrometeorologického ústavu pre ľubovoľné miesto na Slovensku.

Pre každé pridané miesto vytvorí zariadenie so štyrmi obrázkovými entitami:

| Entita | Model | Dosah | Aktualizácia |
|---|---|---|---|
| ECMWF meteogram (10 dní) | ECMWF | 10 dní | 2× denne |
| ECMWF EPS epsgram | ansámbel ECMWF | 8 dní | 2× denne |
| ALADIN meteogram | ALADIN 4,5 km | ~3 dni | 4× denne |
| A-LAEF epsgram | ansámbel A-LAEF | ~2,5 dňa | 2× denne |

Integrácia sama hľadá najnovší zverejnený beh modelu (každých 15 minút) a obrázok
stiahne iba vtedy, keď vyjde nový. Súčasťou je aj karta pre dashboard so záložkami.

## Inštalácia

### HACS (odporúčané)
1. HACS → ⋮ → **Vlastné repozitáre** → pridaj `https://github.com/spikerHC/ha-shmu-meteogram`, typ **Integrácia**.
2. Nainštaluj **SHMÚ Meteogram** a reštartuj Home Assistant.

### Ručne
Skopíruj priečinok `custom_components/shmu_meteogram` do `config/custom_components/` a reštartuj HA.

## Nastavenie

**Nastavenia → Zariadenia a služby → Pridať integráciu → SHMÚ Meteogram**

* **Názov miesta** – ľubovoľný názov (napr. Banská Štiavnica).
* **ID miesta SHMÚ** – otvor na shmu.sk [meteogram](https://www.shmu.sk/sk/?page=1186),
  vyber miesto a z adresy skopíruj číslo za `nwp_mesto=` (alebo vlož celú adresu).
  Banská Štiavnica má ID `31444`.

Miest môžeš pridať koľko chceš – každé je samostatné zariadenie.

## Karta

Karta sa zaregistruje automaticky (po inštalácii obnov prehliadač). V dashboarde
**Pridať kartu → SHMÚ Meteogram**, alebo v YAML:

```yaml
type: custom:shmu-meteogram-card
location_id: 31444      # nepovinné – bez neho zoberie prvé miesto
default_tab: ecmwf      # nepovinné: ecmwf | ecmwf_eps | aladin | alaef
title: Počasie          # nepovinné
```

Záložky prepínajú modely, ťuknutím na graf sa otvorí vo veľkom, odkaz pod grafom
otvorí stránku na shmu.sk.

## Atribúty entít

`model_run` (čas behu modelu v UTC), `source_url`, `shmu_page`, `shmu_product`, `location_id`.

## Upozornenie

Grafy sú majetkom SHMÚ a integrácia ich iba zobrazuje zo stránky shmu.sk. SHMÚ
meteogramy publikuje len pre miesta na Slovensku. Projekt nie je spojený so SHMÚ.
