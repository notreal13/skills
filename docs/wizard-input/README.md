# Исправление внешнего навыка wizard

Патч устраняет потерю ввода, когда имя переменной вызывающего скрипта совпадает с локальной переменной помощника `ask` или `ask_secret`. Патч добавляет регрессионный тест с вымышленным вводом.

Исходник — [mattpocock/skills](https://github.com/mattpocock/skills), каталог `skills/engineering/wizard`, дерево `e396d3ba97c723a78ffd350fb14a3c409137b306`. Лицензия исходника — [MIT](LICENSE.upstream).

Проверь применимость патча в каталоге установленного навыка. После успешной проверки примени патч и запусти тест. Подставь абсолютный путь к патчу из этого репозитория.

```bash
git apply --check /path/to/skills/docs/wizard-input/fix.patch &&
  git apply /path/to/skills/docs/wizard-input/fix.patch &&
  bash test-template.sh
```

После обновления `wizard` повторно проверь применимость патча к новой версии.
