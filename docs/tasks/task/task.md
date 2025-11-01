прокси:
212.118.61.38:12323:14a67729ce636:625ecc10ef

сценарий:

1. Открыть страницу https://www.idealista.com/ c старт хедерами
2. Найти input //\*[@id="campoBus"]
3. Вписать Barcel выбрать первое
4. Подождать поверки капчи
5. Найти кнопку //\*[@id="showAllLink"]
   <a id="showAllLink" class="show-all-link btn action" href="/venta-viviendas/barcelona-barcelona/" title="Ver las 11.960 viviendas">
   Ver las 11.960 viviendas
   </a>

6. Нажать и подождать загрузки списка
7. Найти первый объект /html/body/div[2]/div/div/main/section[1]/article[1]/div[1]/a
8. Кликнуть на него
9. Подождать 5 секунд
10. Сохранить финальные хедеры / куки в сессию
11. Отправить сессию (пока что сохранить в json)
