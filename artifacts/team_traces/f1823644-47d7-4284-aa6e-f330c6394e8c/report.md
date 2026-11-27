# Звіт мультиагентної системи рецептів

- Статус: approved
- Ітерації: 1 / 3

## Рецепт
```json
{
  "title": "Торт Поєднання Наполеону та Джоконди",
  "description": "Неймовірний авторський десерт, який поєднує в собі крихкі листкові коржі наполеону, ніжний заварний крем та вишуканий мигдалевий бісквіт джоконда.",
  "ingredients": [
    {
      "name": "мигдалеве борошно",
      "quantity": 150.0,
      "unit": "г",
      "type": "main",
      "id": 185,
      "parent_id": 109
    },
    {
      "name": "цукрова пудра",
      "quantity": 150.0,
      "unit": "г",
      "type": "main",
      "id": 32,
      "parent_id": null
    },
    {
      "name": "яйце куряче",
      "quantity": 3.0,
      "unit": "шт",
      "type": "main",
      "id": 57,
      "parent_id": null
    },
    {
      "name": "яєчний білок",
      "quantity": 3.0,
      "unit": "шт",
      "type": "main",
      "id": 186,
      "parent_id": 7
    },
    {
      "name": "цукор",
      "quantity": 30.0,
      "unit": "г",
      "type": "main",
      "id": 68,
      "parent_id": null
    },
    {
      "name": "вершкове масло",
      "quantity": 40.0,
      "unit": "г",
      "type": "main",
      "id": 11,
      "parent_id": 10
    },
    {
      "name": "пшеничне борошно",
      "quantity": 35.0,
      "unit": "г",
      "type": "main",
      "id": 110,
      "parent_id": 109
    },
    {
      "name": "молоко",
      "quantity": 500.0,
      "unit": "мл",
      "type": "liquid",
      "id": 8,
      "parent_id": null
    },
    {
      "name": "яйце куряче",
      "quantity": 2.0,
      "unit": "шт",
      "type": "main",
      "id": 57,
      "parent_id": null
    },
    {
      "name": "цукор",
      "quantity": 150.0,
      "unit": "г",
      "type": "main",
      "id": 68,
      "parent_id": null
    },
    {
      "name": "крохмаль",
      "quantity": 40.0,
      "unit": "г",
      "type": "main",
      "id": 187,
      "parent_id": null
    },
    {
      "name": "вершкове масло",
      "quantity": 50.0,
      "unit": "г",
      "type": "main",
      "id": 11,
      "parent_id": 10
    },
    {
      "name": "ванільний екстракт",
      "quantity": 5.0,
      "unit": "ч. л.",
      "type": "spice",
      "id": 93,
      "parent_id": null
    },
    {
      "name": "листкове тісто",
      "quantity": 500.0,
      "unit": "г",
      "type": "main",
      "id": 189,
      "parent_id": 188
    }
  ],
  "steps": [
    "Для приготування мигдалевого бісквіта джоконда ретельно збийте в блендері або кухонному комбайні 150 г мигдалевого борошна з 150 г цукрової пудри та трьома курячими яйцями до утворення пишної та густої світлої маси.",
    "В окремому чистому посуді збийте 3 яєчні білки з 30 г цукру до стійких та щільних піків, після чого акуратно силіконовою лопаткою введіть їх у мигдалеву суміш ручними рухами знизу вгору, щоб зберегти повітряність тіста.",
    "Додайте до отриманого тіста 40 г розтопленого вершкового масла і 35 г пшеничного борошна, обережно перемішайте та випікайте бісквіт у застеленій пергаментом формі при температурі 200 градусів близько 12 хвилин до золотистого кольору.",
    "Для приготування класичного заварного крем-мусу змішайте в сотейнику 500 мл молока, 2 курячі яйця, 150 г цукру та 40 г крохмалю, поставте на середній вогонь і постійно помішуйте віночком до загустіння маси.",
    "Зніміть заварну основу з вогню, додайте 50 г вершкового масла та ванільний екстракт, накрийте харчовою плівкою в контакт і залиште охолоджуватися до кімнатної температури перед подальшим збиванням.",
    "Для листкової частини наполеону візьміть 500 г готового листкового тіста, розкачайте його тонким шаром, рясно наколіть виделкою по всій поверхні та випікайте в духовій шафі при 200 градусах приблизно 15 хвилин до гарного рум'янцю.",
    "Зберіть торт у прямокутній формі, чергуючи шари хрусткого листкового тіста наполеону, ніжний заварний крем та просочений мигдалевий бісквіт джоконда, після чого поставте десерт у холодильник мінімум на 8 годин для повної просотки."
  ],
  "cooking_time_minutes": 120
}
```

## Ingredient match
```json
{
  "matched": [
    {
      "id": 185,
      "name": "мигдалеве борошно",
      "parentId": 109
    },
    {
      "id": 32,
      "name": "цукрова пудра",
      "parentId": null
    },
    {
      "id": 57,
      "name": "яйце куряче",
      "parentId": null
    },
    {
      "id": 186,
      "name": "яєчний білок",
      "parentId": 7
    },
    {
      "id": 68,
      "name": "цукор",
      "parentId": null
    },
    {
      "id": 11,
      "name": "вершкове масло",
      "parentId": 10
    },
    {
      "id": 110,
      "name": "пшеничне борошно",
      "parentId": 109
    },
    {
      "id": 8,
      "name": "молоко",
      "parentId": null
    },
    {
      "id": 57,
      "name": "яйце куряче",
      "parentId": null
    },
    {
      "id": 68,
      "name": "цукор",
      "parentId": null
    },
    {
      "id": 187,
      "name": "крохмаль",
      "parentId": null
    },
    {
      "id": 11,
      "name": "вершкове масло",
      "parentId": 10
    },
    {
      "id": 93,
      "name": "ванільний екстракт",
      "parentId": null
    },
    {
      "id": 189,
      "name": "листкове тісто",
      "parentId": 188
    }
  ],
  "suggestions": [
    {
      "source_name": "мигдалеве борошно",
      "canonical_name": "мигдалеве борошно",
      "quantity": 150.0,
      "unit": "г",
      "type": "main",
      "parent_name": "борошно"
    },
    {
      "source_name": "цукрова пудра",
      "canonical_name": "цукрова пудра",
      "quantity": 150.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "курячі яйця",
      "canonical_name": "яйце куряче",
      "quantity": 3.0,
      "unit": "шт",
      "type": "main"
    },
    {
      "source_name": "яєчні білки",
      "canonical_name": "яєчний білок",
      "quantity": 3.0,
      "unit": "шт",
      "type": "main",
      "parent_name": "яйце куряче"
    },
    {
      "source_name": "цукор",
      "canonical_name": "цукор",
      "quantity": 30.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "вершкове масло",
      "canonical_name": "вершкове масло",
      "quantity": 40.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "пшеничне борошно",
      "canonical_name": "пшеничне борошно",
      "quantity": 35.0,
      "unit": "г",
      "type": "main",
      "parent_name": "борошно"
    },
    {
      "source_name": "молоко",
      "canonical_name": "молоко",
      "quantity": 500.0,
      "unit": "мл",
      "type": "liquid"
    },
    {
      "source_name": "курячі яйця крем",
      "canonical_name": "яйце куряче",
      "quantity": 2.0,
      "unit": "шт",
      "type": "main"
    },
    {
      "source_name": "цукор крем",
      "canonical_name": "цукор",
      "quantity": 150.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "крохмаль",
      "canonical_name": "крохмаль",
      "quantity": 40.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "вершкове масло крем",
      "canonical_name": "вершкове масло",
      "quantity": 50.0,
      "unit": "г",
      "type": "main"
    },
    {
      "source_name": "ванільний екстракт",
      "canonical_name": "ванільний екстракт",
      "quantity": 5.0,
      "unit": "ч. л.",
      "type": "spice"
    },
    {
      "source_name": "листкове тісто",
      "canonical_name": "листкове тісто",
      "quantity": 500.0,
      "unit": "г",
      "type": "main"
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
      "title": "Торт Поєднання Наполеону та Джоконди",
      "ingredients": [
        {
          "id": 185,
          "name": "мигдалеве борошно",
          "quantity": 150.0,
          "unit": "г",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 32,
          "name": "цукрова пудра",
          "quantity": 150.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 57,
          "name": "яйце куряче",
          "quantity": 3.0,
          "unit": "шт",
          "type": "main"
        },
        {
          "id": 186,
          "name": "яєчний білок",
          "quantity": 3.0,
          "unit": "шт",
          "type": "main",
          "parent_id": 7
        },
        {
          "id": 68,
          "name": "цукор",
          "quantity": 30.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 11,
          "name": "вершкове масло",
          "quantity": 40.0,
          "unit": "г",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 110,
          "name": "пшеничне борошно",
          "quantity": 35.0,
          "unit": "г",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 8,
          "name": "молоко",
          "quantity": 500.0,
          "unit": "мл",
          "type": "liquid"
        },
        {
          "id": 57,
          "name": "яйце куряче",
          "quantity": 2.0,
          "unit": "шт",
          "type": "main"
        },
        {
          "id": 68,
          "name": "цукор",
          "quantity": 150.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 187,
          "name": "крохмаль",
          "quantity": 40.0,
          "unit": "г",
          "type": "main"
        },
        {
          "id": 11,
          "name": "вершкове масло",
          "quantity": 50.0,
          "unit": "г",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 93,
          "name": "ванільний екстракт",
          "quantity": 5.0,
          "unit": "ч. л.",
          "type": "spice"
        },
        {
          "id": 189,
          "name": "листкове тісто",
          "quantity": 500.0,
          "unit": "г",
          "type": "main",
          "parent_id": 188
        }
      ],
      "steps": [
        "Для приготування мигдалевого бісквіта джоконда ретельно збийте в блендері або кухонному комбайні 150 г мигдалевого борошна з 150 г цукрової пудри та трьома курячими яйцями до утворення пишної та густої світлої маси.",
        "В окремому чистому посуді збийте 3 яєчні білки з 30 г цукру до стійких та щільних піків, після чого акуратно силіконовою лопаткою введіть їх у мигдалеву суміш ручними рухами знизу вгору, щоб зберегти повітряність тіста.",
        "Додайте до отриманого тіста 40 г розтопленого вершкового масла і 35 г пшеничного борошна, обережно перемішайте та випікайте бісквіт у застеленій пергаментом формі при температурі 200 градусів близько 12 хвилин до золотистого кольору.",
        "Для приготування класичного заварного крем-мусу змішайте в сотейнику 500 мл молока, 2 курячі яйця, 150 г цукру та 40 г крохмалю, поставте на середній вогонь і постійно помішуйте віночком до загустіння маси.",
        "Зніміть заварну основу з вогню, додайте 50 г вершкового масла та ванільний екстракт, накрийте харчовою плівкою в контакт і залиште охолоджуватися до кімнатної температури перед подальшим збиванням.",
        "Для листкової частини наполеону візьміть 500 г готового листкового тіста, розкачайте його тонким шаром, рясно наколіть виделкою по всій поверхні та випікайте в духовій шафі при 200 градусах приблизно 15 хвилин до гарного рум'янцю.",
        "Зберіть торт у прямокутній формі, чергуючи шари хрусткого листкового тіста наполеону, ніжний заварний крем та просочений мигдалевий бісквіт джоконда, після чого поставте десерт у холодильник мінімум на 8 годин для повної просотки."
      ]
    },
    {
      "language": "en",
      "title": "Napoleon and Joconde Fusion Cake",
      "ingredients": [
        {
          "id": 185,
          "name": "almond flour",
          "quantity": 150.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 32,
          "name": "powdered sugar",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 57,
          "name": "chicken egg",
          "quantity": 3.0,
          "unit": "pcs",
          "type": "main"
        },
        {
          "id": 186,
          "name": "egg white",
          "quantity": 3.0,
          "unit": "pcs",
          "type": "main",
          "parent_id": 7
        },
        {
          "id": 68,
          "name": "sugar",
          "quantity": 30.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "butter",
          "quantity": 40.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 110,
          "name": "wheat flour",
          "quantity": 35.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 8,
          "name": "milk",
          "quantity": 500.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 57,
          "name": "chicken egg",
          "quantity": 2.0,
          "unit": "pcs",
          "type": "main"
        },
        {
          "id": 68,
          "name": "sugar",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 187,
          "name": "starch",
          "quantity": 40.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "butter",
          "quantity": 50.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 93,
          "name": "vanilla extract",
          "quantity": 5.0,
          "unit": "tsp",
          "type": "spice"
        },
        {
          "id": 189,
          "name": "puff pastry",
          "quantity": 500.0,
          "unit": "g",
          "type": "main",
          "parent_id": 188
        }
      ],
      "steps": [
        "To make the Joconde almond sponge cake, thoroughly beat 150 g of almond flour with 150 g of powdered sugar and three chicken eggs in a blender or food processor until a lush, thick, and light mixture forms.",
        "In a separate clean bowl, beat 3 egg whites with 30 g of sugar until stiff and dense peaks form, then gently fold them into the almond mixture using a silicone spatula with bottom-to-top motions to preserve the airy texture of the batter.",
        "Add 40 g of melted butter and 35 g of wheat flour to the resulting batter, mix gently, and bake the sponge cake in a parchment-lined pan at 200 degrees for about 12 minutes until golden brown.",
        "To make the classic pastry cream mousse, mix 500 ml of milk, 2 chicken eggs, 150 g of sugar, and 40 g of starch in a saucepan, place over medium heat, and whisk constantly until the mixture thickens.",
        "Remove the pastry cream base from the heat, add 50 g of butter and vanilla extract, cover with plastic wrap touching the surface, and let it cool to room temperature before further whipping.",
        "For the Napoleon puff pastry layers, take 500 g of ready-made puff pastry, roll it out thinly, prick it thoroughly with a fork all over the surface, and bake in the oven at 200 degrees for approximately 15 minutes until nicely golden.",
        "Assemble the cake in a rectangular mold, alternating layers of crisp Napoleon puff pastry, delicate pastry cream, and soaked Joconde almond sponge cake, then refrigerate the dessert for at least 8 hours for complete soaking."
      ]
    },
    {
      "language": "pl",
      "title": "Ciasto Połączenie Napoleona i Joconde",
      "ingredients": [
        {
          "id": 185,
          "name": "mąka migdałowa",
          "quantity": 150.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 32,
          "name": "cukier puder",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 57,
          "name": "jajko kurze",
          "quantity": 3.0,
          "unit": "szt",
          "type": "main"
        },
        {
          "id": 186,
          "name": "białko jajka",
          "quantity": 3.0,
          "unit": "szt",
          "type": "main",
          "parent_id": 7
        },
        {
          "id": 68,
          "name": "cukier",
          "quantity": 30.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "masło",
          "quantity": 40.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 110,
          "name": "mąka pszenna",
          "quantity": 35.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 8,
          "name": "mleko",
          "quantity": 500.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 57,
          "name": "jajko kurze",
          "quantity": 2.0,
          "unit": "szt",
          "type": "main"
        },
        {
          "id": 68,
          "name": "cukier",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 187,
          "name": "skrobia",
          "quantity": 40.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "masło",
          "quantity": 50.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 93,
          "name": "ekstrakt waniliowy",
          "quantity": 5.0,
          "unit": "łyżeczka",
          "type": "spice"
        },
        {
          "id": 189,
          "name": "ciasto francuskie",
          "quantity": 500.0,
          "unit": "g",
          "type": "main",
          "parent_id": 188
        }
      ],
      "steps": [
        "Aby przygotować migdałowy biszkopt Joconde, dokładnie ubij w blenderze lub robocie kuchennym 150 g mąki migdałowej z 150 g cukru pudru i trzema jajkami na puszystą i gęstą, jasną masę.",
        "W osobnym czystym naczyniu ubij 3 białka jaj z 30 g cukru na sztywną pianę, a następnie delikatnie wmieszaj je za pomocą silikonowej łopatki do masy migdałowej ruchami od dołu do góry, aby zachować puszystość ciasta.",
        "Do otrzymanego ciasta dodaj 40 g roztopionego masła i 35 g mąki pszennej, ostrożnie wymieszaj i piecz biszkopt w formie wyłożonej papierem do pieczenia w temperaturze 200 stopni przez około 12 minut na złoty kolor.",
        "Aby przygotować klasyczny krem budyniowy, wymieszaj w rondelku 500 ml mleka, 2 jajka, 150 g cukru i 40 g skrobi, postaw na średnim ogniu i stale mieszaj trzepaczką do zgęstnienia masy.",
        "Zdejmij bazę budyniową z ognia, dodaj 50 g masła oraz ekstrakt waniliowy, przykryj folią spożywczą w kontakcie i pozostaw do ostygnięcia do temperatury pokojowej przed dalszym ubijaniem.",
        "Do przygotowania warstwy z ciasta francuskiego weź 500 g gotowego ciasta francuskiego, rozwałkuj je cienko, gęsto nakłuj widelcem po całej powierzchni i piecz w piekarniku w temperaturze 200 stopni przez około 15 minut na ładny złoty kolor.",
        "Złóż ciasto w prostokątnej formie, naprzemiennie układając warstwy chrupiącego ciasta francuskiego Napoleona, delikatnego kremu budyniowego oraz nasączonego biszkoptu migdałowego Joconde, a następnie wstaw deser do lodówki na co najmniej 8 godzin do całkowitego nasączenia."
      ]
    },
    {
      "language": "de",
      "title": "Napoleon und Joconde Fusionskuchen",
      "ingredients": [
        {
          "id": 185,
          "name": "Mandelmehl",
          "quantity": 150.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 32,
          "name": "Puderzucker",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 57,
          "name": "Hühnerei",
          "quantity": 3.0,
          "unit": "Stk",
          "type": "main"
        },
        {
          "id": 186,
          "name": "Eiweiß",
          "quantity": 3.0,
          "unit": "Stk",
          "type": "main",
          "parent_id": 7
        },
        {
          "id": 68,
          "name": "Zucker",
          "quantity": 30.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "Butter",
          "quantity": 40.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 110,
          "name": "Weizenmehl",
          "quantity": 35.0,
          "unit": "g",
          "type": "main",
          "parent_id": 109
        },
        {
          "id": 8,
          "name": "Milch",
          "quantity": 500.0,
          "unit": "ml",
          "type": "liquid"
        },
        {
          "id": 57,
          "name": "Hühnerei",
          "quantity": 2.0,
          "unit": "Stk",
          "type": "main"
        },
        {
          "id": 68,
          "name": "Zucker",
          "quantity": 150.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 187,
          "name": "Stärke",
          "quantity": 40.0,
          "unit": "g",
          "type": "main"
        },
        {
          "id": 11,
          "name": "Butter",
          "quantity": 50.0,
          "unit": "g",
          "type": "main",
          "parent_id": 10
        },
        {
          "id": 93,
          "name": "Vanilleextrakt",
          "quantity": 5.0,
          "unit": "TL",
          "type": "spice"
        },
        {
          "id": 189,
          "name": "Blätterteig",
          "quantity": 500.0,
          "unit": "g",
          "type": "main",
          "parent_id": 188
        }
      ],
      "steps": [
        "Für den Joconde-Mandelbiskuit 150 g Mandelmehl mit 150 g Puderzucker und drei Hühnereiern in einem Blender oder einer Küchenmaschine gründlich zu einer luftigen, dicken und hellen Masse aufschlagen.",
        "In einer separaten sauberen Schüssel 3 Eiweiße mit 30 g Zucker steif schlagen, dann vorsichtig mit einem Silikonspatel in einer Aufwärtsbewegung unter die Mandelmasse heben, um die Luftigkeit des Teigs zu bewahren.",
        "40 g geschmolzene Butter und 35 g Weizenmehl unter den Teig heben, vorsichtig vermengen und den Biskuit in einer mit Backpapier ausgelegten Form bei 200 Grad etwa 12 Minuten goldbraun backen.",
        "Für die klassische Konditorencreme 500 ml Milch, 2 Hühnereier, 150 g Zucker und 40 g Stärke in einem Topf verrühren, bei mittlerer Hitze erwärmen und ständig mit dem Schneebesen rühren, bis die Masse eindickt.",
        "Die Cremebasis vom Herd nehmen, 50 g Butter und Vanilleextrakt hinzufügen, mit Frischhaltefolie direkt auf der Oberfläche abdecken und vor dem weiteren Aufschlagen auf Raumtemperatur abkühlen lassen.",
        "Für den Blätterteigteil des Napoleons 500 g fertigen Blätterteig nehmen, dünn ausrollen, auf der gesamten Oberfläche reichlich mit einer Gabel einstechen und im Ofen bei 200 Grad etwa 15 Minuten goldbraun backen.",
        "Den Kuchen in einer rechteckigen Form schichten, dabei abwechselnd Schichten aus knusprigem Napoleon-Blätterteig, zarter Konditorencreme und getränktem Joconde-Mandelbiskuit einfügen, und den Dessert danach für mindestens 8 Stunden zum Durchziehen in den Kühlschrank stellen."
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

## Помилки ingredient DB
- Інгредієнт 'яєчний білок' вже має інший parentId (7).