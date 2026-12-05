# English–Hmar Grammar & Phrase Dictionary

*Grounded in **Pathien Lekhabu Inthieng (BSI)** — Hmar Common Language Bible (`HMARCLBSI`, 66 books, 1,189 chapters, 30,951 verse lines, 20,021 unique word forms).*  
*Source corpus:* `Pathien_Lekhabu_Inthieng_HMARCLBSI.json`

---

## 1. Orthography & Special Characters

Hmar uses the Latin alphabet with six diacritic/special letters observed across the corpus:

| Character | Usage & Frequency in Corpus | Examples |
|---|---|---|
| **ṭ / Ṭ** | Retroflex/dental *t* (`ṭ`: 8,854; `Ṭ`: 265) | *ṭha* (good), *ṭawngṭai* (pray), *ṭhuoi* (lead), *ṭi* (fear) |
| **â / Â** | Long/marked *a* (`â`: 45,251; `Â`: 42) | *vân* (sky/heaven), *hrât* (strong), *dâm* (and/such as), *ân* (3rd pl./sg. marker) |
| **ê / Ê** | Long/marked *e* (`ê`: 14,871; `Ê`: 2) | *khawvêl* (world), *hmêl* (face), *pêk* (give), *êm êm* (very) |
| **î / Î** | Long/marked *i* (`î`: 6,991; `Î`: 6) | *tîr* (beginning/send), *îtthîk* (envy), *mîn* (me/us + marker) |
| **ô** | Long/marked *o* | *sâwm* / *bô* (note: `ô` is rare in HMARCLBSI; `o` and `aw` are standard) |
| **û / Û** | Long/marked *u* (`û`: 8,754; `Û`: 1) | *sûng* (inside), *tûkhawm* (whoever), *inthûk* (deep), *Isûn* (Jesus + ergative) |


### Pronunciation & IPA Key *(from Upa Dr. VL Tluonga Bapui, `dictionary-004.json`)*
- **ṭ** is pronounced `/ts/` (e.g., *ṭha* `/tsa:/`).
- **hr / hm / hn / hl** represent voiceless sonorants `/rh/`, `/mh/`, `/nh/`, `/lh/` (e.g., *hriet* `/rhiet/`, *hmangai* `/mha-ngai/`).
- **â, ê, î, û** indicate long vowels `/a:/`, `/e:/`, `/i:/`, `/u:/`.
- Full 43,509-entry lexicon available in `Hmar_Unified_Lexicon.json` (searchable via `hmar_lookup.py`).

---

## 2. Word Order & Sentence Structure

Hmar is a **Subject–Object–Verb (SOV)** language with **postpositions** (markers follow the noun phrase) and **topic/demonstrative markers** (`chun`, `chu`, `hin`, `hi`).

- **Basic transitive clause:**  
  `A tîrin Pathienin hnuoi le vân a siem a.` *(GEN 1:1)*  
  Literally: *In the beginning, God [ergative `-in`] earth and heaven [3sg `a`] made.*
- **Copular / equative clause (`... a nih` / `... ka nih`):**  
  `Thu chu Pathien a nih.` *(JHN 1:1)* — *"The Word was/is God."*  
  `Kei hi lampui le thutak le hringna ka nih.` *(JHN 14:6)* — *"I am the way and the truth and the life."*
- **Topic & Focus markers:**
  - **chu / chun**: distal/narrative topic marker (*that / as for*). `chun` appears 37,934 times and `chu` 33,521 times.
  - **hi / hin**: proximal demonstrative/topic marker (*this / here*). `hi` appears 6,929 times and `hin` 3,315 times.

---

## 3. Pronouns & Agreement Prefixes

Hmar verbs take a **pre-verbal subject agreement prefix** (`ka`, `i`, `a`, `ei`, `kan`, `in`, `an`).

| Person | Independent Pronoun | Subject Prefix | Possessive | Example from Corpus |
|---|---|---|---|---|
| **1st Sg (I / my)** | **kei / keima** | **ka** | **ka** | *Kei ... ka nih* (JHN 14:6), *ka Pathien* (RUT 1:16) |
| **2nd Sg (you / your)** | **nang / nangma** | **i** | **i** | *i Pathien* (RUT 1:16), *i hmangai ding a nih* (MAT 22:37) |
| **3rd Sg (he/she/it)** | **ama** | **a** | **a** | *ama chu* (JHN 3:16), *a hmuh* (JHN 1:38) |
| **1st Pl Incl (we incl.)** | **eini** | **ei** | **ei** | *eini lai* (JHN 1:14), *ei hriet a* (ROM 8:28) |
| **1st Pl Excl (we excl.)** | **keini** | **kan** | **kan** | *kan fâkkhawpin* (MAT 6:11), *kan bathai* (MAT 6:12) |
| **2nd Pl (you pl.)** | **nangni** | **in** | **in** | *nangni chu* (MAT 6:9), *in kâwngkhihaiah* (MAT 10:9) |
| **3rd Pl (they / their)** | **anni** | **an** | **an** | *anni chu* (GEN 1:26), *an hmu hlak* (MAT 7:8) |

### Object, Reflexive & Indefinite Pronouns
- **mi**: 1st-person object (*me / us*) — *mi pe la* ("give us", MAT 6:11), *mi ngaidamla* ("forgive us", MAT 6:12), *a mi sukhrâttu* ("who strengthens me", PHP 4:13).
- **che / cheu**: 2nd-person sg./pl. object (*you*) — *a pêk che* ("gives you", EXO 20:12), *an hal cheu a* ("they revile you", MAT 5:11).
- **tûkhawm ... (chu)**: *whoever / anyone who* — *tûkhawm a ring taphawt chu* (JHN 3:16).
- **ieng ang ... khawm**: *whatsoever / of whatever kind* — *inthiengnawna ieng ang khawm* (LEV 5:3), *Ieng ang hmangruo khawm thil iengkim thawthei a um nawh* ("No tool of any kind can do everything").
- **iengkim**: *everything / all things* — *iengkim a tuor hrâm hrâm a* (1CO 13:7).
- **po po**: *all / whole* — *i lungril po poin* ("with all your heart", PRO 3:5).

---

## 4. Nouns, Plurals & Postpositions

- **Plural suffix `-hai`**: *mihai* (people), *vênghai* (neighbors, EXO 20:16), *inchûktirhai* (disciples, MAT 16:13), *thilhringhai* (living creatures).
- **Agentive / Ergative / Instrumental `-in` / `-n`**: marks the subject of a transitive verb or instrument — *Pathienin* (God [did], GEN 1:1), *Isûn* (Jesus [said], JHN 14:6), *i lungril po poin* (with all your heart, PRO 3:5).
- **Locative `-ah` / `-a`**: *in / at / on / to* — *tlângah* (on the mountain, MAT 5:1), *Hremhmuna* (in hell, MAT 10:28), *Dân lekhabuah* (in the book of the Law, LUK 10:26).
- **Common Postpositions:**

| Hmar | English Meaning | Example |
|---|---|---|
| **kuomah / kuoma** | to, with, toward (a person) | *a kuomah* ("to him/her", JHN 14:6) |
| **dingin / dinga** | for, in order to | *an ṭhatna dingin* ("for their good", ROM 8:28) |
| **leiin** | because of, on account of | *Krista leiin* ("for Christ's sake", 2CO 12:10) |
| **chunga / chungah** | over, upon, against | *nga chunga* ("over the fish", GEN 1:26) |
| **hnuoia / hnuoiah** | under, beneath | *vân hnuoia* ("under heaven", GEN 1:9) |
| **tieng / tiengah** | toward, side | *eini tieng* ("on our side", ROM 8:31) |
| **le** | and, with | *hnuoi le vân* ("earth and heaven", GEN 1:1) |
| **angin / angtakin** | like, as | *eini angtakin* ("like us", GEN 1:26) |
| **zâra** | through, by means of | *Krista zâra chun* ("through Christ", PHP 4:13) |

---

## 5. Verbs: Tense, Aspect, Mood & Derivation

### Tense & Aspect Markers (Post-Verbal)
| Marker | Function | Corpus Example |
|---|---|---|
| **a / ta** | Narrative past / clause-final particle | *a siem a* ("made", GEN 1:1), *a ta* ("said", GEN 1:3) |
| **tah** | Perfect / completed action (*already / has*) | *a hung um tah a* ("there was / came to be", GEN 1:3) |
| **zing** | Continuous / ongoing (*still / keep doing*) | *a awp zing a* ("was hovering", GEN 1:2), *hring zing a tih* ("will keep living", JHN 11:25) |
| **hlak** | Habitual / general truth (*usually / always*) | *an hmu hlak* ("they find", MAT 7:8), *ka lâwm hlak a nih* ("I rejoice", 2CO 12:10) |
| **ding (a nih)** | Future / obligation (*will / must / shall*) | *i hmangai ding a nih* ("you shall love", MAT 22:37) |
| **tih** | Future assertion (*will*) | *hring zing a tih* ("shall live", JHN 11:25) |
| **ngai nawh** | Never / does not habitually | *a uong nawh a... an tlung ngai nawh* (1CO 13:4, JHN 14:6) |

### Negation, Causative & Reciprocal
- **Negation (`naw` / `nawh` / `lo`)**: placed after the verb — *a ṭha nawh* ("it is not good", GEN 2:18), *ṭi naw ro* ("do not fear", MAT 10:28), *zui lo ding chein* (RUT 1:16).
- **Causative prefix `suk-`**: turns an adjective/verb into *"make X"* — `hrât` (strong) → `sukhrât` (strengthen, PHP 4:13); `hlum` (die) → `sukhlum` (kill, MAT 10:28); `suol` (wrong) → `suksuol` (sin/wrong, MAT 18:21); `nawmnat` → `suknawmnat` (persecute, MAT 5:10).
- **Reciprocal/Reflexive prefix `in-`**: *inremna* (peace/reconciliation, MAT 5:9), *inchang* (become/transform, JHN 1:14), *inṭanna* (beginning, MAT 5).
- **Imperatives:**
  - **ro** (plural polite/command): *Hni ro* ("Ask", MAT 7:7), *ṭi naw ro* ("Do not fear", MAT 10:28)
  - **rawh** (singular command): *chawimawi rawh* ("honor", EXO 20:12)
  - **raw se** (3rd-person jussive *"let..."*): *Var hung um raw se* ("Let there be light", GEN 1:3)
  - **la** (softened request/conditional imperative): *mi pe la* ("give us", MAT 6:11), *ring la* ("trust", PRO 3:5)

### Person-Marking & Future Tense Alternations *(verified from PMST-Hmar `0012`)*
- **Uncertain vs. Certain Future:**
  - *Uncertain / general future (`[SubjPrefix] + Verb + ding`):* `ka fe ding` ("I will/am to go"), `kan fe ding` (1pl.excl), `ei fe ding` (1pl.incl).
  - *Certain / assertive future (`Verb-ng + [SubjPrefix] + tih`):* `fêng ka tih` ("I shall certainly go"), `fêng kan tih` (1pl.excl), `fêng ei tih` (1pl.incl), `hmûng in tih` ("you pl. shall find", MAT 7:7).
- **Emphatic Future Negation (`Verb + naw + ning / mei nih / ti nih / ti niu`):**
  - 1st sg: `fe naw ning` ("I certainly won't go"); 1st pl.incl: `fe naw mei nih` ("we certainly won't"); 2nd sg: `fe naw ti nih`; 2nd pl: `fe naw ti niu`; 3rd person: `... naw nih / ... ngai naw mei nih` (*Ruongtui Reader*, p. 21).
- **Asymmetric Object Clitic Order (1st vs. 2nd Person):**
  - **1st-person object `mi` precedes the verb:** `[SubjPrefix] + mi + Verb` (`i mi hmu` = "you see me/us", `a mi sukhrâttu` = "who strengthens me", PHP 4:13).
  - **2nd-person object `che / cheu` follows the verb (and `ding`/`tih`):** `[SubjPrefix] + Verb + (ding) + che/cheu` (`ka hmu che` = "I see you", `ka hmu ding che`, `hmûng ka ti che`).

---

## 6. Questions, Conjunctions & Discourse Markers

### Interrogatives (marked with **`am`**)
- **Ieng am ...?** — *What?* (`Ieng am in zawng a?` = "What are you seeking?", JHN 1:38)
- **Tu am ...?** — *Who?* (`...tu am a nih an tih a?` = "who do they say... is?", MAT 16:13)
- **Khâwlai am ...?** — *Where?* (`Khâwlai am i um a?` = "Where are you staying?", JHN 1:38)
- **Ieng zât am ...?** — *How many / how much?* (`vawi ieng zât am...?` = "how many times?", MAT 18:21)

### Conjunctions & Connectors
- **Chun** — *And / Then / Now* (narrative connector, 37,934 occurrences)
- **Chuongchun** — *Therefore / So / Thus* (3,251 occurrences)
- **Chuleiin** — *Therefore / For this reason* (2CO 12:10)
- **Nisienlakhawm** — *However / Nevertheless* (RUT 1:16)
- **ruok chu** — *but / on the other hand* (1CO 13:6, GAL 5:22)
- **khawm** — *also / even* (MAT 22:39)
- **sih a / ni si** — *for / because* (explanatory clause-final, MAT 5:3, JAS 1:12)
- **amanih** — *or* (EXO 20:17)
- **dâm** — *and / such as* (listing particle, 1CO 13:13, GAL 5:22)

---

## 7. Numbers & Ordinals

| Number | Cardinal / Form in Corpus | Ordinal (`-na`) | Corpus Reference |
|---|---|---|---|
| **1** | **khat / khât** | **khatna** (first) | *ni khatna* (GEN 1:5), *khât nei* (JHN 3:16) |
| **2** | **hni / pahni** | **hnina** (second) | *ni hnina* (GEN 1:8), *sâwm le pahni* (12, REV 22:2) |
| **3** | **thum / pathum** | **thumna** (third) | *ni thumna* (GEN 1:13), *hienghai pathum* (1CO 13:13) |
| **4** | **li** | **lina** (fourth) | *ni lina* (GEN 1:19) |
| **5** | **nga** | **ngana** (fifth) | *ni ngana* (GEN 1:23) |
| **6** | **ruk** | **rukna** (sixth) | *ni rukna* (GEN 1:31) |
| **7** | **sari** | **sari** (seventh) | *ni sari nia chun* (GEN 2:2), *vawi sari* (MAT 18:21) |
| **12** | **sâwm le pahni** | — | *chi tum sâwm le pahnia ra* (REV 22:2) |

---

## 8. English–Hmar Core Vocabulary & Phrase Dictionary

### A. People, Family & Society
| English | Hmar | Pronunciation (IPA) | Corpus Reference |
|---|---|---|---|
| God | **Pathien** | /pa-thien/ | GEN 1:1 |
| Lord | **Lalpa** | /lal-pa:/ | PSA 23:1 |
| Person / Human | **mihriem** | /mi-rhiem/ | GEN 1:26 |
| People | **mihai** | — | MAT 16:13 |
| Father | **pa** | /pa:/ | EXO 20:12, JHN 14:6 |
| Mother | **nu** | /nu:/ | EXO 20:12 |
| Son / Child | **naupa / nau** | — | JHN 3:16, MAT 5:9 |
| Brother / Sibling | **unau** | /u:na:u/ | MAT 18:21 |
| Man / Husband | **pasal** | /pa-sal/ | GEN 1:27 |
| Woman / Wife | **nuhmei** | — | GEN 1:27, EXO 20:17 |
| Neighbor | **vênghai** | — | EXO 20:16, MAT 22:39 |
| Teacher | **inchûktirtu** | — | JHN 1:38 |
| Disciple / Student | **inchûktirhai** | — | MAT 16:13 |
| Shepherd | **berâmpu** | /be-ra:m-pu:/ | PSA 23:1 |
| King / Ruler | **lal** | /lal/ | — |
| Servant | **suok / siehlaw** | /suok/ | EXO 20:17, REV 22:3 |
| Enemy | **hmêlma / dotu** | /mhe:l-ma:/ | MAT 10:36, PSA 23:5 |

### B. Nature, Time & World
| English | Hmar | Pronunciation (IPA) | Corpus Reference |
|---|---|---|---|
| World | **khawvêl** | /kho-ve:l/ | JHN 3:16 |
| Earth / Land | **hnuoi / ram** | /nhuoi/ | GEN 1:1, EXO 20:12 |
| Sky / Heaven | **vân** | /va:n/ | GEN 1:1 |
| Light | **var** | /var/ | GEN 1:3 |
| Darkness | **inthim** | /in-thim/ | GEN 1:2 |
| Day / Daytime | **ni / sûn** | /ni:/ | GEN 1:5 |
| Night | **zân** | /za:n/ | GEN 1:5 |
| Morning | **zîngtieng** | /zi:ng-tieng/ | GEN 1:5 |
| Evening | **zântieng** | — | GEN 1:5 |
| Today | **vawisûn** | /voi-su:n/ | MAT 6:11 |
| Water | **tui** | /tui/ | GEN 1:2, PSA 23:2 |
| Sea | **tuisuoriet** | /tui-suo-riet/ | GEN 1:10 |
| River | **vadung** | /va-dung/ | REV 22:1 |
| Mountain | **tlâng** | — | MAT 5:1 |
| Tree | **thing** | /thing/ | GEN 1:12, REV 22:2 |
| Grass / Green pasture | **hlohna** | — | GEN 1:30, PSA 23:2 |
| Way / Road / Path | **lampui** | /lam-pui/ | PRO 3:6, JHN 14:6 |
| House | **in** | /in/ | PSA 23:6, EXO 20:17 |
| Life | **hringna** | /rhing-na:/ | JHN 14:6, JHN 3:16 |
| Death | **thina** | /thi:na:/ | PSA 23:4 |
| Body | **taksa** | /tak-sa:/ | MAT 10:28 |
| Spirit / Soul | **thlarau** | /thla-ra:u/ | GEN 1:2, MAT 5:3 |
| Heart / Mind | **lungril / lungvar** | — | PRO 3:5, MAT 22:37 |
| Face | **hmêl** | /mhe:l/ | REV 22:4 |
| Name | **hming** | /mhing/ | PSA 23:3, REV 22:4 |
| Tool / Instrument | **hmangruo** | — | EXO 30:27 |

### C. Qualities, Virtues & Abstract Nouns
| English | Hmar | Pronunciation (IPA) | Corpus Reference |
|---|---|---|---|
| Love | **hmangaina** | — | 1CO 13:4, GAL 5:22 |
| Faith / Trust | **ringna** | /ring-na:/ | 1CO 13:13 |
| Hope | **beiseina** | /bei-sei-na/ | 1CO 13:13 |
| Joy | **hlimna** | — | GAL 5:22 |
| Peace | **inremna** | — | MAT 5:9, GAL 5:22 |
| Truth | **thutak** | /thu-tak/ | JHN 14:6, 1CO 13:6 |
| Goodness | **ṭhatna** | /tsat-na:/ | PSA 23:6, GAL 5:22 |
| Mercy / Grace | **lunginsietna / zângaina** | — | JHN 1:14, MAT 5:7 |
| Patience | **dawtheina** | — | GAL 5:22 |
| Righteousness | **felna** | — | PSA 23:3, MAT 5:6 |
| Good | **ṭha** | /tsa:/ | GEN 1:4 |
| Great / Glorious | **ropui** | /rou-pui/ | 1CO 13:13, JHN 1:14 |
| Holy / Pure | **inthieng** | /in-thieng/ | MAT 5:8 |
| Strong | **hrât** | /rha:t/ | 2CO 12:10 |
| Weak | **hrâtnaw** | — | 2CO 12:10 |
| Blessed / Happy | **hamṭha** | /ham-tsa/ | MAT 5:3, JAS 1:12 |
| Evil / Sin | **suol** | /suol/ | 1CO 13:5, MAT 6:13 |
| Lie / Falsehood | **khêl / inkhêl** | /khe:l/ | EXO 20:16, REV 22:15 |
| Forever / Eternal | **kumkhuoin / chatuon** | — | PSA 23:6, JHN 3:16 |

### D. Common Verbs
| English | Hmar | Pronunciation (IPA) | Corpus Reference |
|---|---|---|---|
| Be / Exist | **um / nih** | /um/ | GEN 1:2, JHN 1:1 |
| Say / Speak | **ti / hril** | /ti:/ | GEN 1:3, MAT 5:2 |
| Make / Create | **siem** | /siem/ | GEN 1:1 |
| Do / Work | **thaw** | /tho:/ | PHP 4:13, GEN 2:2 |
| Go | **fe** | — | RUT 1:16, JHN 14:6 |
| Come | **hung** | /hung/ | MAT 16:13, REV 22:17 |
| See / Find | **hmu** | /mhu:/ | GEN 1:4, MAT 7:7 |
| Look at | **en** | /en/ | GEN 1:4 |
| Know | **hriet** | /rhiet/ | ROM 8:28 |
| Love | **hmangai** | /mha-ngai/ | JHN 3:16, MAT 22:37 |
| Trust / Believe | **ring** | /ring/ | PRO 3:5, JHN 3:16 |
| Give | **pêk / pe** | /pe:k/ | JHN 3:16, MAT 6:11 |
| Ask / Request | **hni** | /nhi:/ | MAT 7:7 |
| Seek / Search | **zawng** | /zong/ | MAT 7:7, JHN 1:38 |
| Knock | **nawk** | /nok/ | MAT 7:7 |
| Forgive | **ngaidam** | /nga:i-dam/ | MAT 6:12, MAT 18:21 |
| Follow | **zui** | /zui/ | RUT 1:16, JHN 1:38 |
| Lead / Guide | **ṭhuoi** | /tsuoi/ | PSA 23:2, MAT 6:13 |
| Pray | **ṭawngṭai** | — | MAT 6:9 |
| Live | **hring** | /rhing/ | JHN 11:25 |
| Die | **thi** | /thi:/ | JHN 11:25 |
| Kill | **sukhlum / that** | /suk-lhum/ | MAT 10:28, EXO 20:13 |
| Fear / Be afraid | **ṭi** | /tsi:/ | PSA 23:4, MAT 10:28 |
| Rejoice / Be glad | **lâwm** | /lo:m/ | 2CO 12:10 |
| Endure / Bear | **tuor (hrâm hrâm)** | /tuor/ | 1CO 13:7, JAS 1:12 |
| Honor / Respect | **chawimawi** | — | EXO 20:12 |
| Strengthen | **sukhrât** | /suk-rha:t/ | PHP 4:13 |
| Teach | **inchûktir** | — | MAT 5:2 |

### E. Ready-to-Use Phrases (Verified Parallel Sentences)
| English Phrase | Hmar Phrase | Reference |
|---|---|---|
| In the beginning | **A tîrin** | GEN 1:1, JHN 1:1 |
| It is not good | **A ṭha nawh** | GEN 2:18 |
| What are you looking for? | **Ieng am in zawng a?** | JHN 1:38 |
| Where are you staying? | **Khâwlai am i um a?** | JHN 1:38 |
| Give us today our daily bread | **Vawisûn hin kan fâkkhawpin bu mi pe la** | MAT 6:11 |
| Forgive us our debts | **Kan bathai hi mi ngaidamla** | MAT 6:12 |
| Do not be afraid | **Ṭi naw ro** | MAT 10:28 |
| Ask, and it will be given to you | **Hni ro, chuongchun, pêkin um in tih** | MAT 7:7 |
| Seek, and you will find | **Zawng ro, chuongchun, hmûng in tih** | MAT 7:7 |
| Trust in the Lord with all your heart | **I lungril po poin LALPA chu ring la** | PRO 3:5 |
| Love your neighbor as yourself | **Nangma în hmangai angin i vênghai khawm i hmangai ding a nih** | MAT 22:39 |
| Where you go I will go | **I fena phawtah fêng ka ta** | RUT 1:16 |
| I can do all things through Christ who strengthens me | **A mi sukhrâttu Krista zâra chun iengkim ka thaw thei a nih** | PHP 4:13 |
| Love is patient, love is kind | **Hmangaina chu a dawthei a, ngil a nei a** | 1CO 13:4 |
| The greatest of these is love | **A hi poa a ropuitak chu hmangaina hi a nih** | 1CO 13:13 |

---

## 9. Modern Prose Discourse Connectors & Clause Templates *(Ruongtui Reader)*

*Extracted from 7 digitized canonical Hmar texts (~21,118 words across folklore, travel narrative, biography, reflective essays, and customary law).*

### A. Clause-Chaining & Narrative Flow
| Function | Hmar Frame | Example / Pattern |
|---|---|---|
| **Simultaneous action ("While doing X...")** | `Chuonga [clause] lai chun, ...` / `[Verb] lai zingin, ...` | *Chuonga lâwm hril thei ruollovin ka ngîr zing lai chun...* ("While I stood there with unspeakable joy...") |
| **Sequential completion ("After doing X...")** | `[Verb] zo hnungin, ...` / `[Clause] hnunga chun, ...` | *Damdawi a hung inchûk zo hnung, kum 1937 khan...* ("After completing his medical studies, in 1937...") |
| **Immediate trigger ("As soon as / When...")** | `[Clause] phing leh / phingleh, ...` / `[Clause] charin, ...` | *Îmû intuo ka hang tum charin ka lungrilah thil pakhat a hung lût a.* ("Just as I tried to fall asleep, one thought entered my mind.") |
| **Causal ("Because / Since...")** | `[Clause] leiin, ...` / `[Clause] lei kha a lo ni a.` | *...lamtung rinum ka lo hraw hmasa hlak lei kha a lo ni a.* ("...it was because I had first walked the hard uphill path.") |
| **Purpose ("In order to / So that...")** | `[Verb] theina dingin, ...` / `[Noun/Verb] dingin, ...` | *...lekhathiem an hung suok ṭuk ṭuk theina dingin...* ("...so that scholars might emerge in numbers...") |
| **Concessive ("Although / Even though...")** | `[Clause] sienkhawm, ...` / `Nisienlakhawm, ...` / `Amiruokchu, ...` | *A damsûng kum hi sâwt naw sienkhawm, a thilthaw hi a tam a.* ("Although his years of life were not long, his deeds were many.") |
| **Contrastive ("Not A, but B")** | `... lei ni loin, ... lei chau a nih.` / `... ruok chu ...` | *...i mi chawimawi nuom lei ni loin, nangma'n lâwn inrimna i pumpel nuom lei chau a nih.* |

### B. Nominalization, Reported Speech & Loanword Integration
- **Abstract noun / quality clauses (`a + [Adj/Verb] + -zie`):** `a hlutzie` (*its value*), `an ropuizie` (*their greatness*), `a ṭangkaizie` (*its usefulness*), `a nizie` (*the fact that it is / its nature*).
- **Manner / method (`[Verb] + dân`):** `a khawsak dân` (*how they live*), `hmang dân` (*how to use*), `ro inrêlbâwl dân` (*how governance is administered*).
- **Equative explanation (`... ti hi a nih` / `... a lo ni zing el`):** wraps a long explanation cleanly into a single balanced SOV sentence.
- **Direct & indirect reporting:** `"[Quote]" tiin a dawn a` (*replied saying "..."*), `... tia hriet a nih` (*is known as ...*), `... nia hril a nih` (*is said to be ...*).
- **Technical & modern English loan integration:** Keep specialized modern terms in English and attach standard Hmar suffixes with or without hyphens: `-hai` (plural: `nutritionist-hai`), `-in` (ergative/instrumental), `-ah` (locative: `Calcutta University-a inthawkin`), or postpositions (`balance of nature dân`, `class room sûnga`).

### C. Lexical Sense Disambiguation & Casual Contractions *(Verified in `hmardict` & `HMARCLBSI`)*
- **`nawr` vs. `tur` vs. `nam`:**
  - **`nawr`** (`/nor/`): push forward (*hmatieng an nawr pei*), make a demand (*hotuhai ngên*), or press/urge someone's will; **`nawr lui` / `nawrlui`** = *compel, coerce, be pushy* (`nawrluina` = coercion/pressure). *(Watch out for lookalikes `inawr` = hunchback/carrying a child, and `nawr nawr` = fluttering in the wind.)*
  - **`tur`** (`/tur/`, short vowel): hurry, hasten, or prompt/provoke someone (*tur inhmaw*, *tur sek*; Gen 19:15 *"Lota chu an tur a"*).
  - **`nam`**: physical push/shove/jostle (*mipui innêk*).
- **`tûr` vs. `tuor` (and casual `tûr pui`):**
  - **Canonical `tûr`** (`/tu:r/`, long vowel): (1) *poison, venom* (*rûl tûr*, *thina tûr*, *tûr nei*), or (2) *strong, pungent potency* (as of spirits/liquor). *(Note: Mizo uses `tûr`/`tur` as a future/purpose marker where Hmar uses **`ding` / `dingin`**.)*
  - **Colloquial contraction of `tuor`:** In casual spoken/chat Hmar, **`tuor`** (*suffer, endure*, 171 Bible hits) is often shortened phonetically to **`tûr`**—for example, casual **`ka tûr pui che`** (*"I feel your suffering / I'm suffering with you"*). In standard written Hmar, always write **`tuor`** and **`tuorpui`** (*suffer with, sympathize*, 9 Bible hits).

---

## 10. Genre & Register Sentence Patterns (Books, Literature, Poetry, Casual)

*Empirical register benchmarks measured across `Range` (110.6k words), `Ruongtui Reader` (20.9k words), `HMARCLBSI` Poetry (`PSA`/`PRO`/`SNG`, 71.5k words), `Siar Lêra` lyrics, and anonymized casual Hmar chat (89.5k words).*

| Register | Avg Sent Len | Signature Frames (USE) | Forms to AVOID |
|---|---:|---|---|
| **Formal Books & Non-Fiction** | **~22.7 words** | `[Time/Cause] -> [Subj-in] -> [Obj] -> [Verb]`; `a ni nawh`; `naw rawh`; `ding a nih`; `ta nawh`; `amanih`; `suk-` (adj) vs `in-...-tir` (verb); `... lei ni loin, ... lei chau a nih` | Left-to-right English relative calques; prophetic `-ng + tih` in ordinary prose; `-hai` after numerals; Mizo leaks (`chuan`, `tawh`, `tur`, `hriat`, `thawmhnaw`); `tr`/`o` ASCII clusters |
| **Literature & Storytelling** | **~17.7 words** | `Tienlai ... hlak an ni a`; `Chu zo chun`; `[Clause] phing leh`; `... hlak a nih` / `... el ta a`; `a + [Adj/Verb] + -zie`; vivid ideophones (`buon buon`, `zat zat`, `vung vung`, `thên thên`, `chêl chûl`, `duol duol`) | Overuse of dry academic connectors (`chuleiin`, `nisienlakhawm`); flattening reduplicatives into bare verbs |
| **Poetry & Song Lyrics** | **~17.3 words** | Poetic endings (`ing e`, `ini e`, `-ng + ka che / nawng ka che / naw ni che`); contracted `di'n`; `Aw ...` vocatives; `ang` similes; 2-line I-Thou parallelism (`chu`, `ka`/`i`/`mi`); compact `... huna` / `... hma chu` | Dry prose connectors (`amiruokchu`, `chuleiin`, `nisienlakhawm`, `chuongchun`), analytical `... ding a nih` / `... a ni nawh`, or raw English jargon |
| **Casual Reading & Chat** | **~15.3 words** | Short turns; high inclusive `ei`; softer `naw` / `raw`; `am` questions; `hih`/`khah`, `dam`, `leh`, `el`/`met`; natural English code-switching (`train-a`) | Stiff sermon/essay syntax inside dialogue; in edited casual print/SFT, fix raw typos (`tr`/`o`, `em` for `am`, colloquial `tûr` -> `tuor`) |

### Shared Hmar–Mizo Words vs. Genuine Mizo Bleeds
- **Pure Mizo bleeds to replace:** `chuan` -> `chun`, `tawh` -> `tah`, `tur` (future) -> `ding`, `zirtir`/`zirtirtu` -> `inchûktir`/`inchûktirtu`, `rilru` -> `lungril`, `neih` -> `nei`, `tumruh` -> `tumru`, `tuifinriet` -> `tuisuoriet`, `pawimawh` -> `pawimaw`, `hmasawn` -> `hmasâwn`, `tih-` causatives -> `suk-`.
- **Shared words valid in Hmar (do not blindly ban):** `ringawt` (*simply*, 20 Bible hits), `zawk` (*briefly*, `a en zawk a`, vs Mizo comparative `zâwk` -> `lem`), `ngawi ngawi` (*deeply*, vs Mizo `ngawi` *silent* -> `to`), `inchaw`/`chaw` (*buy*, vs Mizo `chaw` *rice* -> `bu`), `êm` (`êm êm` = *very*, vs Mizo `em?` -> `am`), `hlauh` (*happily by chance*, vs Mizo *unfortunately/mistakenly* -> `palh`/`dêr`), `lo` (subordinate negation/farm/toward, vs main-clause final `nawh`), `tih` (future marker), `bâwk`, `tlung`, `mak`, `lâwm`, `hlîm`, `thlang`.
