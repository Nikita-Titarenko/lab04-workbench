# Звіт мультиагентної системи рецептів

- Статус: approved
- Ітерації: 1 / 3

## Рецепт
```json
{
  "title": "Запечений лосось у соєвому соусі",
  "description": "Ніжний та соковитий лосось, запечений у пікантному соєвому соусі з делікатним солодкуватим смаком. Страва чудово підійде як для святкового столу, так і для легкої вечері.",
  "ingredients": [
    {
      "name": "лосось",
      "quantity": 500.0,
      "unit": "г",
      "type": "main",
      "id": 97,
      "parent_id": null
    },
    {
      "name": "соєвий соус",
      "quantity": 50.0,
      "unit": "мл",
      "type": "liquid",
      "id": 88,
      "parent_id": null
    },
    {
      "name": "цукрова пудра",
      "quantity": 1.0,
      "unit": "ч. л.",
      "type": "spice",
      "id": 32,
      "parent_id": null
    }
  ],
  "steps": [
    "Підготуйте свіже філе лосося (риба може бути алергеном), ретельно промийте його під проточною холодною водою та повністю обсушіть за допомогою паперових рушників від зайвої вологи перед подальшим маринуванням у соусі.",
    "Візьміть глибоку та зручну миску, у якій будете готувати маринад для риби, та з'єднайте в ній якісний соєвий соус разом із невеликою кількістю ароматної цукрової пудри, ретельно помішуючи вінчиком до розчинення кристалів.",
    "Покладіть підготовлені шматочки риби у миску з приготованим маринадом, обережно переверніть їх кілька разів і залиште маринуватися при кімнатній температурі приблизно на п'ятнадцять хвилин для насичення смаком.",
    "Розігрійте духову шафу до температури двісті градусів за Цельсієм, застеліть деко шматком пергаментного паперу та викладіть замариноване філе лосося шкіркою донизу, залишаючи невеликі відстані між шматочками.",
    "Поставте деко з рибою у попередньо розігріту духовку та запікайте протягом п'ятнадцяти хвилин до появи апетитної скоринки та повної готовності ніжного філе всередині, слідкуючи за тим, щоб воно не пересушилося."
  ],
  "cooking_time_minutes": 30
}
```

## Ingredient match
```json
{
  "matched": [
    {
      "id": 97,
      "name": "лосось",
      "parentId": null
    },
    {
      "id": 88,
      "name": "соєвий соус",
      "parentId": null
    },
    {
      "id": 32,
      "name": "цукрова пудра",
      "parentId": null
    }
  ],
  "suggestions": [
    {
      "source_name": "лосось",
      "canonical_name": "лосось"
    },
    {
      "source_name": "соєвий соус",
      "canonical_name": "соєвий соус"
    },
    {
      "source_name": "цукрова пудра",
      "canonical_name": "цукрова пудра"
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
      "title": "Запечений лосось у соєвому соусі",
      "ingredients": [
        {
          "id": 97,
          "name": "лосось",
          "quantity": 500.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 88,
          "name": "соєвий соус",
          "quantity": 50.0,
          "unit": "мл",
          "type": "liquid"
        },
        {
          "id": 32,
          "name": "цукрова пудра",
          "quantity": 1.0,
          "unit": "ч. л.",
          "type": "spice"
        }
      ],
      "steps": [
        "Підготуйте свіже філе лосося (риба може бути алергеном), ретельно промийте його під проточною холодною водою та повністю обсушіть за допомогою паперових рушників від зайвої вологи перед подальшим маринуванням у соусі.",
        "Візьміть глибоку та зручну миску, у якій будете готувати маринад для риби, та з'єднайте в ній якісний соєвий соус разом із невеликою кількістю ароматної цукрової пудри, ретельно помішуючи вінчиком до розчинення кристалів.",
        "Покладіть підготовлені шматочки риби у миску з приготованим маринадом, обережно переверніть їх кілька разів і залиште маринуватися при кімнатній температурі приблизно на п'ятнадцять хвилин для насичення смаком.",
        "Розігрійте духову шафу до температури двісті градусів за Цельсієм, застеліть деко шматком пергаментного паперу та викладіть замариноване філе лосося шкіркою донизу, залишаючи невеликі відстані між шматочками.",
        "Поставте деко з рибою у попередньо розігріту духовку та запікайте протягом п'ятнадцяти хвилин до появи апетитної скоринки та повної готовності ніжного філе всередині, слідкуючи за тим, щоб воно не пересушилося."
      ]
    },
    {
      "language": "en",
      "title": "Baked Salmon in Soy Sauce",
      "ingredients": [
        {
          "id": 97,
          "name": "salmon",
          "quantity": 500.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 88,
          "name": "soy sauce",
          "quantity": 50.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 32,
          "name": "powdered sugar",
          "quantity": 1.0,
          "unit": "tsp",
          "type": "spice"
        }
      ],
      "steps": [
        "Prepare fresh salmon fillets, rinse them thoroughly under cold running water, and dry them completely with paper towels from excess moisture before marinating in the sauce.",
        "Take a deep and convenient bowl in which you will prepare the fish marinade, and combine quality soy sauce with a small amount of powdered sugar, stirring thoroughly with a whisk until crystals dissolve.",
        "Place the prepared pieces of fish in the bowl with the prepared marinade, carefully turn them over a few times, and let them marinate at room temperature for about fifteen minutes to absorb the flavor.",
        "Preheat the oven to two hundred degrees Celsius, line a baking sheet with a piece of parchment paper, and place the marinated salmon fillets skin-side down, leaving small distances between the pieces.",
        "Put the baking sheet with the fish into the preheated oven and bake for fifteen minutes until a delicious crust appears and the tender fillet is fully cooked inside, making sure not to dry it out."
      ]
    },
    {
      "language": "pl",
      "title": "Pieczony łosoś w sosie sojowym",
      "ingredients": [
        {
          "id": 97,
          "name": "łosoś",
          "quantity": 500.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 88,
          "name": "sos sojowy",
          "quantity": 50.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 32,
          "name": "cukier puder",
          "quantity": 1.0,
          "unit": "łyżeczka",
          "type": "spice"
        }
      ],
      "steps": [
        "Przygotuj świeże filet z łososia, dokładnie umyj go pod zimną bieżącą wodą i całkowicie osusz ręcznikami papierowymi z nadmiaru wilgoci przed dalszym marynowaniem w sosie.",
        "Weź głęboką i wygodną miskę, w której przygotujesz marynatę do ryby, i połącz w niej dobrej jakości sos sojowy z niewielką ilością cukru pudru, dokładnie mieszając trzepaczką do rozpuszczenia kryształków.",
        "Umieść przygotowane kawałki ryby w misce z przygotowaną marynatą, ostrożnie obróć je kilka razy i zostaw do zamarynowania w temperaturze pokojowej na około piętnaście minut, aby nasiąknęły smakiem.",
        "Rozgrzej piekarnik do temperatury dwustu stopni Celsjusza, wyłóż blaszkę do pieczenia papierem do pieczenia i ułóż zamarynowane filety z łososia skórą do dołu, zachowując małe odległości między kawałkami.",
        "Włóż blaszkę z rybou do rozgrzanego piekarnika i piecz przez piętnaście minut do pojawienia się apetycznej skórki i pełnej gotowości delikatnego fileta w środku, pilnując, aby go nie przesuszyć."
      ]
    },
    {
      "language": "de",
      "title": "Gebackener Lachs in Sojasauce",
      "ingredients": [
        {
          "id": 97,
          "name": "Lachs",
          "quantity": 500.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 88,
          "name": "Sojasauce",
          "quantity": 50.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 32,
          "name": "Puderzucker",
          "quantity": 1.0,
          "unit": "TL",
          "type": "spice"
        }
      ],
      "steps": [
        "Bereiten Sie frische Lachsfilets vor, spülen Sie sie gründlich unter kaltem fließenden Wasser ab und trocknen Sie sie vor dem Marinieren in der Sauce mit Papiertüchern vollständig von überschüssiger Feuchtigkeit ab.",
        "Nehmen Sie eine tiefe und bequeme Schüssel, in der Sie die Fischmarinade zubereiten, und vermengen Sie hochwertige Sojasauce mit einer kleinen Menge Puderzucker, wobei Sie gründlich mit einem Schneebesen rühren, bis sich die Kristalle auflösen.",
        "Legen Sie die vorbereiteten Fischstücke in die Schüssel mit der zubereiteten Marinade, wenden Sie sie vorsichtig ein paar Mal und lassen Sie sie bei Raumtemperatur etwa fünfzehn Minuten lang marinieren, um den Geschmack aufzunehmen.",
        "Heizen Sie den Ofen auf zweihundert Grad Celsius vor, legen Sie ein Backblech mit Backpapier aus und legen Sie die marinierten Lachsfilets mit der Hautseite nach unten, wobei Sie kleine Abstände zwischen den Stücken lassen.",
        "Schieben Sie das Backblech mit dem Fisch in den vorgeheizten Ofen und backen Sie es fünfzehn Minuten lang, bis eine appetitliche Kruste entsteht und das zarte Filet im Inneren vollständig gar ist, wobei Sie darauf achten, es nicht auszutrocknen."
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