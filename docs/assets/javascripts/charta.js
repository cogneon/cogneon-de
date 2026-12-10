/*
  Wendekarten der Charta (/4010km/): Klick, Tippen, Enter oder Leertaste
  drehen eine Karte um. Auf Geräten mit Maus dreht sie sich zusätzlich
  beim Darüberfahren (CSS). Arbeitet per Ereignis-Delegation, damit es auch
  nach dem Seitenwechsel ohne Neuladen funktioniert.
*/
(function () {
  "use strict";

  function drehen(karte) {
    karte.classList.toggle("ist-gedreht");
  }

  document.addEventListener("click", function (e) {
    var karte = e.target.closest && e.target.closest(".cg-flip");
    if (karte) drehen(karte);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter" && e.key !== " ") return;
    var karte = e.target.closest && e.target.closest(".cg-flip");
    if (!karte) return;
    e.preventDefault();
    drehen(karte);
  });
})();
