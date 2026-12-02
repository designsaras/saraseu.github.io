// GoatCounter analytics (https://www.goatcounter.com): no cookies, no banner.
// The only setting to change is GOATCOUNTER_CODE below.
(function () {
  var GOATCOUNTER_CODE = "GOATCOUNTER_CODE"; // e.g. "saraseu" for saraseu.goatcounter.com

  var PROJECTS = ["maeus", "aus-wien", "divento-pesaro", "signum", "shh", "fata-cornelia"];

  // Same page, one path: "/maeus.html", "/maeus/" and "/maeus" all count as "/maeus".
  function cleanPath(p) {
    p = (p || "/").replace(/\/index\.html$/, "/").replace(/\.html$/, "");
    if (p.length > 1) p = p.replace(/\/+$/, "");
    return p || "/";
  }

  function pageName() {
    var p = cleanPath(location.pathname);
    return p === "/" ? "home" : p.slice(1);
  }

  // Project slug from a link like "/maeus", "maeus.html" or "https://saraseu.com/maeus".
  function projectFromHref(href) {
    try {
      var url = new URL(href, location.href);
      if (url.host !== location.host) return null;
      var slug = cleanPath(url.pathname).slice(1);
      return PROJECTS.indexOf(slug) !== -1 ? slug : null;
    } catch (e) {
      return null;
    }
  }

  var queue = [];
  function send(path, title) {
    var gc = window.goatcounter;
    if (gc && typeof gc.count === "function") {
      gc.count({ path: path, title: title, event: true });
    } else {
      queue.push([path, title]);
    }
  }

  // A click on a project: event "click/<project>", titled with where it was clicked.
  // "where" is home, work, next (the big "next project" link), nav (the ← → arrows).
  function trackProject(slug, where) {
    send("click/" + slug, slug + " (from " + where + ")");
  }
  window.trackProjectClick = function (href, where) {
    var slug = projectFromHref(href);
    if (slug) trackProject(slug, where || pageName());
  };

  document.addEventListener(
    "click",
    function (e) {
      var a = e.target.closest && e.target.closest("a[href]");
      if (!a) return;
      var href = a.getAttribute("href");

      if (/Sara_Seu_CV\.pdf$/.test(href)) {
        send(a.hasAttribute("download") ? "cv/download" : "cv/view", "Curriculum PDF");
        return;
      }

      var slug = projectFromHref(href);
      if (!slug) return;
      var where = pageName();
      if (a.classList.contains("next")) where = "next";
      else if (a.closest("nav")) where = "nav";
      trackProject(slug, where);
    },
    true
  );

  if (!GOATCOUNTER_CODE || GOATCOUNTER_CODE === "GOATCOUNTER_CODE") return; // not set up yet

  window.goatcounter = window.goatcounter || {};
  window.goatcounter.path = function (p) {
    return cleanPath(p.split("?")[0]);
  };

  var s = document.createElement("script");
  s.async = true;
  s.src = "https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter", "https://" + GOATCOUNTER_CODE + ".goatcounter.com/count");
  s.onload = function () {
    var pending = queue;
    queue = [];
    pending.forEach(function (q) {
      send(q[0], q[1]);
    });
  };
  document.head.appendChild(s);
})();
