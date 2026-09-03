(function () {
  "use strict";

  var TYPE_LABEL = { web: "웹게임", wasm: "파이썬", py: "파이썬" };
  var programs = window.PROGRAMS || [];

  var gridEl = document.getElementById("grid");
  var searchEl = document.getElementById("search");
  var countEl = document.getElementById("count");
  var filterEls = Array.prototype.slice.call(
    document.querySelectorAll(".filter-btn")
  );

  var state = { filter: "all", query: "" };

  function matches(p) {
    // 타입 필터: web / python(=wasm|py) / all
    if (state.filter === "web" && p.type !== "web") return false;
    if (state.filter === "python" && p.type === "web") return false;

    if (state.query) {
      var hay = (
        p.title + " " + p.student + " " + p.desc + " " + (p.tags || []).join(" ")
      ).toLowerCase();
      if (hay.indexOf(state.query) === -1) return false;
    }
    return true;
  }

  function cardHTML(p) {
    var isRun = p.type === "web" || p.type === "wasm";
    var primary;
    if (isRun && p.standalone) {
      primary =
        '<a class="btn primary" href="' +
        escapeHTML(p.path) +
        '" target="_blank" rel="noopener">↗ 다른 자리에서 실행!</a>';
    } else if (isRun) {
      primary =
        '<a class="btn primary" href="view.html?app=' +
        encodeURIComponent(p.slug) +
        '">▶ 플레이</a>';
    } else {
      primary =
        '<a class="btn primary" href="code.html?file=' +
        encodeURIComponent(p.slug) +
        '">{ } 코드</a>';
    }

    var secondary = "";
    if (p.type === "wasm") {
      secondary =
        '<a class="btn" href="code.html?file=' +
        encodeURIComponent(p.slug) +
        '">{ } 코드</a>';
    }

    var tags = (p.tags || [])
      .map(function (t) {
        return '<span class="tag">' + escapeHTML(t) + "</span>";
      })
      .join("");

    var thumb = p.thumb
      ? '<div class="card-thumb">' +
        '<img src="' + escapeHTML(p.thumb) + '" alt="' + escapeHTML(p.title) + ' \uc2a4\ud06c\ub9b0\uc0f7" loading="lazy" ' +
        'onerror="this.parentElement.classList.add(\'no-img\')">' +
        "</div>"
      : "";

    return (
      '<article class="card">' +
      thumb +
      '<div class="card-top">' +
      '<span class="badge ' +
      p.type +
      '">' +
      (TYPE_LABEL[p.type] || p.type.toUpperCase()) +
      "</span>" +
      "</div>" +
      "<h2>" +
      escapeHTML(p.title) +
      "</h2>" +
      '<div class="student">' +
      escapeHTML(p.student) +
      "</div>" +
      '<p class="desc">' +
      escapeHTML(p.desc || "") +
      "</p>" +
      '<div class="tags">' +
      tags +
      "</div>" +
      '<div class="card-actions">' +
      primary +
      secondary +
      "</div>" +
      "</article>"
    );
  }

  function escapeHTML(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
      }[c];
    });
  }

  function render() {
    var list = programs.filter(matches);
    countEl.textContent = list.length + " / " + programs.length + "개 입고";

    if (!list.length) {
      gridEl.innerHTML =
        '<div class="empty">그런 게임은 입고 안 됐는데요? 🕹️</div>';
      return;
    }
    gridEl.innerHTML = list.map(cardHTML).join("");
  }

  filterEls.forEach(function (btn) {
    btn.addEventListener("click", function () {
      filterEls.forEach(function (b) {
        b.classList.remove("active");
      });
      btn.classList.add("active");
      state.filter = btn.dataset.filter;
      render();
    });
  });

  searchEl.addEventListener("input", function () {
    state.query = searchEl.value.trim().toLowerCase();
    render();
  });

  render();
})();
