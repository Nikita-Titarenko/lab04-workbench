# Звіт мультиагентної системи рецептів

- Статус: approved
- Ітерації: 1 / 3

## Рецепт
```json
{
  "title": "Швидкий особливий український борщ з копченою грудкою",
  "description": "Цей особливий рецепт борщу поєднує в собі традиційний багатий смак та неймовірну швидкість приготування завдяки використанню курячої копченої грудки.",
  "ingredients": [
    {
      "name": "грудка",
      "quantity": 300.0,
      "unit": "г",
      "type": "main",
      "id": 183,
      "parent_id": 182
    },
    {
      "name": "буряк",
      "quantity": 2.0,
      "unit": "шт",
      "type": "main",
      "id": 33,
      "parent_id": null
    },
    {
      "name": "капуста",
      "quantity": 250.0,
      "unit": "г",
      "type": "main",
      "id": 34,
      "parent_id": null
    },
    {
      "name": "картопля",
      "quantity": 3.0,
      "unit": "шт",
      "type": "main",
      "id": 3,
      "parent_id": null
    },
    {
      "name": "морква",
      "quantity": 1.0,
      "unit": "шт",
      "type": "garnish",
      "id": 4,
      "parent_id": null
    },
    {
      "name": "цибуля",
      "quantity": 1.0,
      "unit": "шт",
      "type": "garnish",
      "id": 5,
      "parent_id": null
    },
    {
      "name": "томатна паста",
      "quantity": 2.0,
      "unit": "ст. л.",
      "type": "liquid",
      "id": 37,
      "parent_id": null
    },
    {
      "name": "вода",
      "quantity": 2.0,
      "unit": "л",
      "type": "liquid",
      "id": 23,
      "parent_id": null
    },
    {
      "name": "сіль",
      "quantity": 1.0,
      "unit": "ч. л.",
      "type": "spice",
      "id": 9,
      "parent_id": null
    }
  ],
  "steps": [
    "На першому етапі приготування нашого особливого швидкого борщу необхідно ретельно підготувати всі інгредієнти: очистіть картоплю, моркву та цибулю, а також наріжте курячу копчену грудку невеликими акуратними кубиками, які допоможуть створити неймовірний та насичений аромат страви за лічені хвилини.",
    "Візьміть свіжий буряк і натріть його на крупній тертці або наріжте дуже тонкими поздовжніми смужками. Розігрійте невелику кількість олії на пательні та обсмажуйте буряк разом із томатною пастою протягом п'яти хвилин, щоб зберегти його яскравий та насичений рубіновий колір під час подальшого варіння.",
    "У велику каструлю налийте необхідну кількість води та доведіть її до активного кипіння на великому вогні. Додайте нарізану картоплю та динно нашатковану білокачанну капусту, після чого зменшіть вогонь і варіть овочі практично до повної м'якості приблизно десять-п'ятнадцять хвилин.",
    "Поки варяться основні овочі, на окремій пательні злегка обсмажте дрібно нарізану ріпчасту цибулю та натерту моркву до красивого золотистого кольору. Додайте в цю овочеву суміш підготовлені раніше шматочки копченої грудки, яка додасть страві пікантної димної нотки та замінить довгий процес варіння традиційного бульйону.",
    "Коли картопля та капуста стануть м'якими, додайте в каструлю обсмажений буряк з томатною пастою та вміст другої пательні з морквою, цибулею і копченою куркою. Ретельно все перемішуйте, посоліть за смаком, доведіть до кипіння та варіть на мінімальному вогні ще близько п'яти хвилин, після чого дайте борщу настоятися перед подачею."
  ],
  "cooking_time_minutes": 35
}
```

## Ingredient match
```json
{
  "matched": [
    {
      "id": 183,
      "name": "грудка",
      "parentId": 182
    },
    {
      "id": 33,
      "name": "буряк",
      "parentId": null
    },
    {
      "id": 34,
      "name": "капуста",
      "parentId": null
    },
    {
      "id": 3,
      "name": "картопля",
      "parentId": null
    },
    {
      "id": 4,
      "name": "морква",
      "parentId": null
    },
    {
      "id": 5,
      "name": "цибуля",
      "parentId": null
    },
    {
      "id": 37,
      "name": "томатна паста",
      "parentId": null
    },
    {
      "id": 23,
      "name": "вода",
      "parentId": null
    },
    {
      "id": 9,
      "name": "сіль",
      "parentId": null
    }
  ],
  "suggestions": [
    {
      "source_name": "Куряча копчена грудка",
      "canonical_name": "грудка",
      "parent_name": "птиця"
    },
    {
      "source_name": "Буряк",
      "canonical_name": "буряк"
    },
    {
      "source_name": "Капуста білокачанна",
      "canonical_name": "капуста"
    },
    {
      "source_name": "Картопля",
      "canonical_name": "картопля"
    },
    {
      "source_name": "Морква",
      "canonical_name": "морква"
    },
    {
      "source_name": "Цибуля ріпчаста",
      "canonical_name": "цибуля"
    },
    {
      "source_name": "Томатна паста",
      "canonical_name": "томатна паста"
    },
    {
      "source_name": "Вода",
      "canonical_name": "вода"
    },
    {
      "source_name": "Сіль",
      "canonical_name": "сіль"
    }
  ]
}
```

## Quality review
```json
{
  "verdict": "good",
  "issues": []
}
```

## Translations
```json
{
  "recipes": [
    {
      "language": "uk",
      "title": "Швидкий особливий український борщ з копченою грудкою",
      "ingredients": [
        {
          "id": 183,
          "name": "грудка",
          "quantity": 300.0,
          "unit": "г",
          "type": "main",
          "parent_id": 182
        },
        {
          "id": 33,
          "name": "буряк",
          "quantity": 2.0,
          "unit": "шт",
          "type": "main"
        },
        {
          "id": 34,
          "name": "капуста",
          "quantity": 250.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 3,
          "name": "картопля",
          "quantity": 3.0,
          "unit": "шт",
          "type": "main"
        },
        {
          "id": 4,
          "name": "морква",
          "quantity": 1.0,
          "unit": "шт",
          "type": "garnish"
        },
        {
          "id": 5,
          "name": "цибуля",
          "quantity": 1.0,
          "unit": "шт",
          "type": "garnish"
        },
        {
          "id": 37,
          "name": "томатна паста",
          "quantity": 2.0,
          "unit": "ст. л.",
          "type": "liquid"
        },
        {
          "id": 23,
          "name": "вода",
          "quantity": 2.0,
          "unit": "л",
          "type": "liquid"
        },
        {
          "id": 9,
          "name": "сіль",
          "quantity": 1.0,
          "unit": "ч. л.",
          "type": "spice"
        }
      ],
      "steps": [
        "На першому етапі приготування нашого особливого швидкого борщу необхідно ретельно підготувати всі інгредієнти: очистіть картоплю, моркву та цибулю, а також наріжте курячу копчену грудку невеликими акуратними кубиками, які допоможуть створити неймовірний та насичений аромат страви за лічені хвилини.",
        "Візьміть свіжий буряк і натріть його на крупній тертці або наріжте дуже тонкими поздовжніми смужками. Розігрійте невелику кількість олії на пательні та обсмажуйте буряк разом із томатною пастою протягом п'яти хвилин, щоб зберегти його яскравий та насичений рубіновий колір під час подальшого варіння.",
        "У велику каструлю налийте необхідну кількість води та доведіть її до активного кипіння на великому вогні. Додайте нарізану картоплю та динно нашатковану білокачанну капусту, після чого зменшіть вогонь і варіть овочі практично до повної м'якості приблизно десять-п'ятнадцять хвилин.",
        "Поки варяться основні овочі, на окремій пательні злегка обсмажте дрібно нарізану ріпчасту цибулю та натерту моркву до красивого золотистого кольору. Додайте в цю овочеву суміш підготовлені раніше шматочки копченої грудки, яка додасть страві пікантної димної нотки та замінить довгий процес варіння традиційного бульйону.",
        "Коли картопля та капуста стануть м'якими, додайте в каструлю обсмажений буряк з томатною пастою та вміст другої пательні з морквою, цибулею і копченою куркою. Ретельно все перемішуйте, посоліть за смаком, доведіть до кипіння та варіть на мінімальному вогні ще близько п'яти хвилин, після чого дайте борщу настоятися перед подачею."
      ]
    },
    {
      "language": "en",
      "title": "Fast special Ukrainian borscht with smoked breast",
      "ingredients": [
        {
          "id": 183,
          "name": "breast",
          "quantity": 300.0,
          "unit": "g",
          "type": "main",
          "parent_id": 182
        },
        {
          "id": 33,
          "name": "beetroot",
          "quantity": 2.0,
          "unit": "pcs",
          "type": "main"
        },
        {
          "id": 34,
          "name": "cabbage",
          "quantity": 250.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 3,
          "name": "potato",
          "quantity": 3.0,
          "unit": "pcs",
          "type": "main"
        },
        {
          "id": 4,
          "name": "carrot",
          "quantity": 1.0,
          "unit": "pcs",
          "type": "garnish"
        },
        {
          "id": 5,
          "name": "onion",
          "quantity": 1.0,
          "unit": "pcs",
          "type": "garnish"
        },
        {
          "id": 37,
          "name": "tomato paste",
          "quantity": 2.0,
          "unit": "tbsp",
          "type": "liquid"
        },
        {
          "id": 23,
          "name": "water",
          "quantity": 2.0,
          "unit": "l",
          "type": "liquid"
        },
        {
          "id": 9,
          "name": "salt",
          "quantity": 1.0,
          "unit": "tsp",
          "type": "spice"
        }
      ],
      "steps": [
        "At the first stage of preparing our special fast borscht, it is necessary to carefully prepare all ingredients: peel the potatoes, carrots and onions, and also cut the smoked chicken breast into small neat cubes that will help create an incredible and rich aroma of the dish in minutes.",
        "Take fresh beets and grate them on a coarse grater or cut them into very thin longitudinal strips. Heat a small amount of oil in a pan and fry the beets together with tomato paste for five minutes to preserve their bright and rich ruby color during further cooking.",
        "Pour the required amount of water into a large saucepan and bring it to an active boil over high heat. Add the chopped potatoes and finely shredded white cabbage, then reduce the heat and cook the vegetables almost until completely soft for about ten to fifteen minutes.",
        "While the main vegetables are cooking, lightly fry finely chopped onion and grated carrot in a separate pan until a beautiful golden color. Add the previously prepared pieces of smoked breast to this vegetable mixture, which will add a savory smoky note to the dish and replace the long process of cooking traditional broth.",
        "When the potatoes and cabbage become soft, add the fried beets with tomato paste and the contents of the second pan with carrots, onions and smoked chicken to the pan. Mix everything thoroughly, salt to taste, bring to a boil and cook over minimum heat for about another five minutes, then let the borscht brew before serving."
      ]
    },
    {
      "language": "pl",
      "title": "Szybki specjalny ukraiński barszcz z wędzoną piersią",
      "ingredients": [
        {
          "id": 183,
          "name": "piers",
          "quantity": 300.0,
          "unit": "g",
          "type": "main",
          "parent_id": 182
        },
        {
          "id": 33,
          "name": "burak",
          "quantity": 2.0,
          "unit": "szt",
          "type": "main"
        },
        {
          "id": 34,
          "name": "kapusta",
          "quantity": 250.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 3,
          "name": "ziemniak",
          "quantity": 3.0,
          "unit": "szt",
          "type": "main"
        },
        {
          "id": 4,
          "name": "marchew",
          "quantity": 1.0,
          "unit": "szt",
          "type": "garnish"
        },
        {
          "id": 5,
          "name": "cebula",
          "quantity": 1.0,
          "unit": "szt",
          "type": "garnish"
        },
        {
          "id": 37,
          "name": "koncentrat pomidorowy",
          "quantity": 2.0,
          "unit": "łyżka",
          "type": "liquid"
        },
        {
          "id": 23,
          "name": "woda",
          "quantity": 2.0,
          "unit": "l",
          "type": "liquid"
        },
        {
          "id": 9,
          "name": "sól",
          "quantity": 1.0,
          "unit": "łyżeczka",
          "type": "spice"
        }
      ],
      "steps": [
        "Na pierwszym etapie przygotowania naszego wyjątkowego szybkiego barszczu należy dokładnie przygotować wszystkie składniki: obrać ziemniaki, marchew i cebulę, a także pokroić wędzoną pierś z kurczaka w małe, zgrabne kostki, które pomogą w kilka minut stworzyć niesamowity i bogaty aromat potrawy.",
        "Weź świeże buraki i zetrzyj je na tarce o dużych oczkach lub pokrój w bardzo cienkie podłużne paski. Rozgrzej niewielką ilość oleju na patelni i smaż buraki razem z koncentratem pomidorowym przez pięć minut, aby zachować ich jasny i głęboki rubinowy kolor podczas dalszego gotowania.",
        "Do dużego garnka wlej odpowiednią ilość wody i doprowadź do wrzenia na dużym ogniu. Dodaj pokrojone ziemniaki i drobno poszatkowaną białą kapustę, a następnie zmniejsz ogień i gotuj warzywa prawie do miękkości przez około dziesięć do piętnastu minut.",
        "Podczas gdy główne warzywa się gotują, na osobnej patelni lekko podsmaż drobno posiekaną cebulę i startą marchewkę na ładny złoty kolor. Do tej mieszanki warzywnej dodaj przygotowane wcześniej kawałki wędzonej piersi, które nadadzą potrawie pikantną nutę dymu i zastąpią długi proces gotowania tradycyjnego bulionu.",
        "Gdy ziemniaki i kapusta staną się miękkie, dodaj do garnka podsmażone buraki z koncentratem pomidorowym oraz zawartość drugiej patelni z marchewką, cebulą i wędzonym kurczakiem. Całość dokładnie wymieszaj, dopraw solą do smaku, doprowadź do wrzenia i gotuj na minimalnym ogniu przez kolejne pięć minut, po czym odstaw barszcz do naciągnięcia przed podaniem."
      ]
    },
    {
      "language": "de",
      "title": "Schneller spezieller ukrainischer Borschtsch mit geräucherter Brust",
      "ingredients": [
        {
          "id": 183,
          "name": "Brust",
          "quantity": 300.0,
          "unit": "g",
          "type": "main",
          "parent_id": 182
        },
        {
          "id": 33,
          "name": "Rote Bete",
          "quantity": 2.0,
          "unit": "Stk",
          "type": "main"
        },
        {
          "id": 34,
          "name": "Kohl",
          "quantity": 250.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 3,
          "name": "Kartoffel",
          "quantity": 3.0,
          "unit": "Stk",
          "type": "main"
        },
        {
          "id": 4,
          "name": "Karotte",
          "quantity": 1.0,
          "unit": "Stk",
          "type": "garnish"
        },
        {
          "id": 5,
          "name": "Zwiebel",
          "quantity": 1.0,
          "unit": "Stk",
          "type": "garnish"
        },
        {
          "id": 37,
          "name": "Tomatenmark",
          "quantity": 2.0,
          "unit": "EL",
          "type": "liquid"
        },
        {
          "id": 23,
          "name": "Wasser",
          "quantity": 2.0,
          "unit": "l",
          "type": "liquid"
        },
        {
          "id": 9,
          "name": "Salz",
          "quantity": 1.0,
          "unit": "TL",
          "type": "spice"
        }
      ],
      "steps": [
        "In der ersten Phase der Zubereitung unseres speziellen schnellen Borschts ist es notwendig, alle Zutaten sorgfältig vorzubereiten: Kartoffeln, Karotten und Zwiebeln schälen und die geräucherte Hähnchenbrust in kleine, saubere Würfel schneiden, die dazu beitragen, in wenigen Minuten ein unglaubliches und reichhaltiges Aroma des Gerichts zu erzeugen.",
        "Frische Rote Bete auf einer groben Reibe raspeln oder in sehr dünne Längsstreifen schneiden. Eine kleine Menge Öl in einer Pfanne erhitzen und die Rote Bete zusammen mit Tomatenmark fünf Minuten lang anbraten, um ihre helle und satte rubinrote Farbe beim weiteren Kochen zu erhalten.",
        "Geben Sie die erforderliche Menge Wasser in einen großen Topf und bringen Sie es bei starker Hitze zum Kochen. Die gewürfelten Kartoffeln und den fein geschnittenen Weißkohl hinzufügen, dann die Hitze reduzieren und das Gemüse etwa zehn bis fünfzehn Minuten lang fast weich kochen.",
        "Während das Hauptgemüse kocht, in einer separaten Pfanne fein geschnittene Zwiebeln und geriebene Karotten leicht goldbraun anbraten. Die zuvor vorbereiteten Stücke der geräucherten Brust zu dieser Gemüsemischung geben, was dem Gericht eine pikante Rauchnote verleiht und den langen Prozess des Kochens einer traditionellen Brühe ersetzt.",
        "Wenn Kartoffeln und Kohl weich sind, die gebratene Rote Bete mit Tomatenmark und den Inhalt der zweiten Pfanne mit Karotten, Zwiebeln und geräuchertem Hähnchen in den Topf geben. Alles gründlich vermischen, mit Salz abschmecken, zum Kochen bringen und bei minimaler Hitze noch etwa fünf Minuten kochen lassen, dann den Borschtsch vor dem Servieren ziehen lassen."
      ]
    }
  ]
}
```

## Editor decision
```json
{
  "route": "done",
  "approved": true,
  "revision_notes": []
}
```