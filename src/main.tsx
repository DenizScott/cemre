import { useEffect, useState, useRef, useMemo, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  Compass,
  Tag,
  TicketPercent,
  Store,
  Heart,
  Search,
  ChevronRight,
  ArrowRight,
  ArrowUpRight,
  X,
  Copy,
  Check,
  SlidersHorizontal,
  Share2,
  MapPin,
  ChevronLeft,
  Menu,
  Star,
  ChevronDown,
} from "lucide-react";
import "@fontsource-variable/inter-tight";
import "@fontsource-variable/playfair-display";
import "@fontsource-variable/playfair-display/wght-italic.css";
import "@fontsource/archivo-black";
import "./style.css";
import {
  base,
  shop,
  key,
  primary,
  storesOf,
  storeOf,
  matchesBrand,
  matchesSearch,
  deadline,
  pages,
  pct,
  money,
  date,
  day,
  active,
  changed,
  read,
  url,
  categories,
  sortMix,
  type Item,
  type Feed,
  type Mall,
} from "./lib";
const icons = [Compass, Tag, TicketPercent, Store, Heart];
const nav = ["", "urunler", "kodlar", "markalar", "favoriler"];
const path = location.pathname.replace(/index\.html$/, "");
const home = path === base;
const page = path.replace(shop, "").split("/")[0];
const params = new URLSearchParams(location.search);
const arg = (k: string) => params.get(k) || "";
const cover = (k: string) => base + k + "840.webp";
const fmt = (s: string) =>
  s.length > 5 && s === s.toLocaleUpperCase("tr")
    ? s[0] + s.slice(1).toLocaleLowerCase("tr")
    : s;
const title = (t: string) => t.toLocaleUpperCase("tr");
const all = (a: string[]) =>
  [...new Set(a)].sort((a, b) => a.localeCompare(b, "tr"));
function Mast() {
  return (
    <a className="logo" href={shop} aria-label="Vitrin, keşfet">
      VİTRİN
    </a>
  );
}
function Sheet({
  children,
  close,
  label,
}: {
  children: ReactNode;
  close: () => void;
  label: string;
}) {
  const el = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = el.current!;
    node.showModal();
    document.body.style.overflow = "hidden";
    return () => {
      node.close();
      document.body.style.overflow = "";
    };
  }, []);
  return (
    <dialog
      ref={el}
      aria-label={label}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === el.current) close();
      }}
    >
      <div className="sheet">
        <button className="close round" onClick={close} aria-label="Kapat">
          <X />
        </button>
        {children}
      </div>
    </dialog>
  );
}
function Cover({ items }: { items: Item[] }) {
  const [slide, set] = useState(0);
  const start = useRef<number>(0);
  const frames = [
    ["cover", "Sezonun", "seçkisi", "Moda", "Koleksiyonu keşfet"],
    ["beauty", "Güzellik", "günlüğü", "Güzellik", "Fırsatları keşfet"],
    ["jewels", "İnce", "detaylar", "Aksesuar", "Seçkiyi keşfet"],
  ];
  const [pic, line, accent, cat, cta] = frames[slide];
  const found = items.filter((o) => o.category === cat);
  const featured = found
    .filter((o) => o.price && o.image && o.thumb)
    .sort((a, b) => pct(b) - pct(a));
  const pick =
    featured.find((o) => o.brand === "İpekyol") ||
    featured.find((o) => primary.includes(storeOf(o))) ||
    featured[0];
  const link = pick
    ? url("markalar", { marka: pick.brand, sirala: "indirim", kategori: cat })
    : url("kampanyalar", { kategori: cat });

  const slideTo = (n: number) => set((n + frames.length) % frames.length);
  return (
    <div
      className={"hero " + pic}
      onTouchStart={(e) => (start.current = e.touches[0].clientX)}
      onTouchEnd={(e) => {
        const d = e.changedTouches[0].clientX - start.current;
        if (Math.abs(d) > 55) slideTo(slide - (d > 0 ? 1 : -1));
      }}
    >
      <img
        key={pic}
        className="back"
        src={cover(pic)}
        srcSet={cover(pic) + " 840w, " + base + pic + "1536.webp 1536w"}
        sizes="(max-width: 780px) 100vw, 1240px"
        fetchPriority="high"
        alt=""
      />
      <a href={link} className="heroText" key={accent}>
        <span className="eyebrow">
          <span className="rule" />
          {title(
            pick
              ? pick.brand + " · Seçili üründe %" + pct(pick)
              : "Günün fırsatları",
          )}
        </span>
        <h1>
          {line}
          <br />
          <i>{accent}</i>
        </h1>
        <span className="cta">
          {cta}
          <ArrowUpRight size={17} />
        </span>
      </a>
      <div className="pager">
        {frames.map((f, i) => (
          <button
            key={i}
            onClick={() => set(i)}
            aria-label={f[3] + " seçkisi"}
            aria-pressed={i === slide}
          >
            <span />
          </button>
        ))}
      </div>
      <div className="arrows">
        <button onClick={() => slideTo(slide - 1)} aria-label="Önceki">
          <ChevronLeft />
        </button>
        <button onClick={() => slideTo(slide + 1)} aria-label="Sonraki">
          <ChevronRight />
        </button>
      </div>
    </div>
  );
}
function Section({
  name,
  to,
  children,
}: {
  name: string;
  to?: string;
  children: ReactNode;
}) {
  return (
    <section>
      <div className="row heading">
        <h2>{name}</h2>
        {to && (
          <a href={to}>
            Tümünü gör <ArrowRight size={17} />
          </a>
        )}
      </div>
      {children}
    </section>
  );
}
function Brands() {
  return (
    <div className="labels">
      {primary.map((b) => (
        <a href={url("markalar", { marka: b })} key={b} className={key(b)}>
          {key(b) === "stradivarius" ? "Stradivarius" : b.toUpperCase()}
        </a>
      ))}
    </div>
  );
}
function Photo({ item }: { item: Item }) {
  const [error, fail] = useState(false);
  return item.image && !error ? (
    <img
      loading="lazy"
      referrerPolicy="no-referrer"
      src={item.thumb ? base + "thumbs/" + item.thumb : item.image}
      onError={(e) => {
        if (item.thumb && e.currentTarget.src.includes("/cemre/thumbs/"))
          e.currentTarget.src = item.image!;
        else fail(true);
      }}
      alt={item.title}
    />
  ) : (
    <div className="blank">{item.brand}</div>
  );
}
function ProductGallery({ item }: { item: Item }) {
  const [slide, setSlide] = useState(0);
  const count = (item.views?.length || 0) + 1;
  const start = useRef(0);
  const step = (d: number) => setSlide((n) => (n + d + count) % count);
  return (
    <div
      className="detailPhoto"
      onTouchStart={(e) => (start.current = e.touches[0].clientX)}
      onTouchEnd={(e) => {
        const delta = e.changedTouches[0].clientX - start.current;
        if (Math.abs(delta) > 55) step(delta < 0 ? 1 : -1);
      }}
    >
      {slide === 0 ? (
        <Photo item={item} />
      ) : (
        <img
          key={slide}
          src={base + "looks/" + item.views![slide - 1]}
          alt={item.title + " · " + (slide + 1)}
          onError={() => setSlide(0)}
        />
      )}
      <span className="discount">−%{pct(item)}</span>
      {count > 1 && (
        <>
          <button
            className="round prevLook"
            aria-label="Önceki fotoğraf"
            onClick={() => step(-1)}
          >
            <ChevronLeft />
          </button>
          <button
            className="round nextLook"
            aria-label="Sonraki fotoğraf"
            onClick={() => step(1)}
          >
            <ChevronRight />
          </button>
          <span className="lookCount" aria-live="polite">
            {slide + 1} / {count}
          </span>
        </>
      )}
    </div>
  );
}
const curated = [
  ...primary,
  "Mango",
  "H&M",
  "Oysho",
  "Massimo Dutti",
  "İpekyol",
  "Mavi",
  "Koton",
  "DeFacto",
  "Twist",
  "Penti",
  "Victoria’s Secret",
  "Vakko",
  "Tommy Hilfiger",
  "Calvin Klein",
  "Lacoste",
  "GAP",
  "Guess",
  "M·A·C",
  "KIKO Milano",
  "Watsons",
  "Gratis",
  "Rossmann",
  "Clinique",
  "NARS",
  "Yves Rocher",
  "Bath & Body Works",
  "Nike",
  "adidas",
  "New Balance",
  "Converse",
  "SuperStep",
  "Skechers",
  "Vans",
  "Aldo",
  "Derimod",
];
const curatedKeys = curated.map(key);
function App() {
  const searchBar = (mobile: boolean) => (
    <button
      className={"searchBar " + (mobile ? "mobileSearch" : "")}
      onClick={() => {
        query("");
        show("search");
      }}
    >
      <Search />
      Ürün, marka veya kod ara
    </button>
  );
  const [feed, setFeed] = useState<Feed>();
  const [failed, fail] = useState(false);
  const [now, tick] = useState(Date.now);
  const [modal, show] = useState(""),
    [picked, pick] = useState(arg("id"));
  const [saved, save] = useState(() => read("saved"));
  const [follow, toggle] = useState(() => read("follow"));
  const [search, query] = useState(arg("q"));
  const [limit, extend] = useState(24);
  const [toast, notify] = useState("");
  const [localMode, preferLocal] = useState(() => read("shopHelp"));
  function switchShop(brand: string, enabled: boolean) {
    const next = localMode.filter((b) => b !== brand);
    if (enabled) next.push(brand);
    preferLocal(next);
    try {
      localStorage.setItem("vitrin.shopHelp", JSON.stringify(next));
    } catch {}
    message(
      enabled ? "Mağaza seçenekleri güncellendi" : "Mağaza bağlantısı etkin",
    );
  }
  const [tab, setTab] = useState("Tümü");
  const timer = useRef(0);
  function message(m: string) {
    notify(m);
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => notify(""), 2300);
  }
  useEffect(() => {
    async function load() {
      tick(Date.now());
      try {
        const r = await fetch(base + "feed.json", { cache: "no-cache" });
        if (!r.ok) throw Error();
        setFeed(await r.json());
        fail(false);
      } catch {
        fail(true);
      }
    }
    load();
    const t = setInterval(() => {
      tick(Date.now());
      if (!document.hidden && new Date().getMinutes() % 15 === 0) load();
    }, 60000);
    const visible = () => {
      if (!document.hidden) load();
    };
    document.addEventListener("visibilitychange", visible);
    const pop = () => {
      pick(new URLSearchParams(location.search).get("id") || "");
      show("");
    };
    window.addEventListener("popstate", pop);
    return () => {
      clearInterval(t);
      document.removeEventListener("visibilitychange", visible);
      window.removeEventListener("popstate", pop);
    };
  }, []);
  const items = useMemo(
    () => sortMix((feed?.items || []).filter((o) => active(o, now))),
    [feed, now],
  );
  const malls = feed?.malls || [];
  const brands = useMemo(() => {
    const map = new Map<string, string>();
    for (const b of [
      ...malls.flatMap((m) => m.brands),
      ...Object.keys(feed?.links || {}),
      ...items.flatMap(storesOf),
      ...primary,
    ])
      if (b && key(b)) map.set(key(b), b);
    return all([...map.values()]);
  }, [malls, items, feed]);
  const brand = arg("marka"),
    mall = malls.find((m) => m.id === arg("avm"));
  const beymen = key(brand) === "beymen" && (page === "markalar" || page === "urunler");
  const storeItems = beymen ? items.filter((o) => o.store === "Beymen") : [];
  const labels = all(storeItems.map((o) => o.brand));
  const availableCategories = categories.filter((c) => items.some((o) => o.category === c));
  const storeCategories = availableCategories.filter((c) =>
    storeItems.some((o) => o.category === c && (!arg("etiket") || key(o.brand) === key(arg("etiket")))),
  );
  const selected = items.find((i) => i.id === picked);
  const products = sortMix(
    items
      .filter((o) => o.kind === "product")
      .sort((a, b) => {
        const rank = (o: Item) =>
          curatedKeys.includes(key(storeOf(o)))
            ? curatedKeys.indexOf(key(storeOf(o)))
            : 999;
        return (
          rank(a) - rank(b) ||
          Date.parse(b.firstSeen || b.checked) -
            Date.parse(a.firstSeen || a.checked)
        );
      }),
  );
  const codes = items
    .filter((o) => o.kind === "code")
    .sort(
      (a, b) =>
        Number(a.status === "unverified") - Number(b.status === "unverified"),
    );
  const others = items
    .filter((o) => o.kind === "offer")
    .sort(
      (a, b) =>
        Number(primary.includes(b.brand)) - Number(primary.includes(a.brand)),
    );
  const has = (s: string) => saved.includes(s);
  const follows = (o: Item) =>
    storesOf(o).some((name) => follow.includes(key(name)));
  const displayBrand = (o: Item) =>
    (brand && o.alsoAt?.find((name) => key(name) === key(brand))) || o.brand;
  function mark(k: string, b = false) {
    const old = b ? follow : saved;
    const add = !old.includes(k);
    const out = add ? [k, ...old] : old.filter((x) => x !== k);
    if (b) toggle(out);
    else save(out);
    try {
      localStorage.setItem(
        "vitrin." + (b ? "follow" : "saved"),
        JSON.stringify(out),
      );
      message(
        add
          ? b
            ? "Marka takip ediliyor"
            : "Favorilere eklendi"
          : b
            ? "Takipten çıkarıldı"
            : "Favorilerden çıkarıldı",
      );
    } catch {
      message("Yalnızca bu oturumda saklanacak");
    }
  }
  function open(o: Item) {
    notify("");
    show("");
    pick(o.id);
    const u = new URL(location.href);
    u.searchParams.set("id", o.id);
    history.pushState({ detail: true }, "", u);
  }
  function close() {
    if (picked) {
      if (history.state?.detail) history.back();
      else {
        const u = new URL(location.href);
        u.searchParams.delete("id");
        history.replaceState(null, "", u);
        pick("");
      }
    }
    show("");
  }
  async function copy(c: string) {
    try {
      await navigator.clipboard.writeText(c);
      message("Kopyalandı");
    } catch {
      window.prompt("Kopyala", c);
    }
  }
  function heart(o: Item) {
    return (
      <button
        className={"round like " + (has(o.id) ? "liked" : "")}
        aria-label={has(o.id) ? "Favorilerden çıkar" : "Favorilere ekle"}
        aria-pressed={has(o.id)}
        onClick={() => mark(o.id)}
      >
        <Heart fill={has(o.id) ? "currentColor" : "none"} />
      </button>
    );
  }
  function price(o: Item) {
    return (
      <div className="price">
        <strong>{money(o.price!)}</strong> <del>{money(o.old!)}</del>
      </div>
    );
  }
  function copyBtn(o: Item) {
    return (
      <button
        className="coupon"
        onClick={() => copy(o.code!)}
        aria-label={"Kodu kopyala " + o.code}
      >
        {o.code}
        <Copy size={16} />
      </button>
    );
  }
  function product(o: Item) {
    return (
      <article className="product" key={o.id}>
        <button className="card" onClick={() => open(o)}>
          <div className={o.category === "Güzellik" ? "photo beauty" : "photo"}>
            <Photo item={o} />
            <span className="discount">−%{pct(o)}</span>
          </div>
          <div className="by">
            {o.brand === "İpekyol" ? "İPEKYOL" : o.brand.toUpperCase()}
          </div>
          {o.store && !beymen && <div className="seller">{o.store}’de</div>}
          <div className="pname">{fmt(o.title)}</div>
          {price(o)}
          {o.details && /sepette|kart ile|üyelere/i.test(o.details) && (
            <small>
              {/sepette/i.test(o.details)
                ? "Sepette"
                : /kart ile/i.test(o.details)
                  ? "Kart ile"
                  : "Üyelere özel"}
            </small>
          )}
        </button>
        {heart(o)}
      </article>
    );
  }
  function offer(o: Item) {
    return (
      <article className={"deal " + o.kind} key={o.id}>
        <button className="dealbody" onClick={() => open(o)}>
          <div className="by">
            {displayBrand(o).toUpperCase()}
            {o.alsoAt && " +" + o.alsoAt.length}
          </div>
          <h3>{o.title}</h3>
          <span className="muted">
            {o.channel}
            {o.end && (o.endTime ? " · Bitiş " + deadline(o) : " · " + deadline(o) + " son gün")}
          </span>
          {o.status === "unverified" && <small>Henüz doğrulanmadı</small>}
        </button>
        {heart(o)}
        <div className="row">
          {o.code ? (
            copyBtn(o)
          ) : (
            <span className="label">{o.label || "Fırsat"}</span>
          )}
          <button className="underline" onClick={() => open(o)}>
            Koşullar <ChevronRight size={15} />
          </button>
        </div>
      </article>
    );
  }
  function grid(rows: Item[], rail = false) {
    const p = rows.filter((o) => o.kind === "product"),
      a = rows.filter((o) => o.kind !== "product");
    return (
      <>
        {!!p.length && (
          <div className={"grid " + (rail ? "rail" : "")}>{p.map(product)}</div>
        )}
        {!!a.length && (
          <div className={"deals " + (rail ? "rail" : "")}>{a.map(offer)}</div>
        )}
      </>
    );
  }
  function tabs(labels: string[]) {
    return (
      <div className="tabs">
        {labels.map((k) => (
          <button
            key={k}
            aria-pressed={tab === k}
            onClick={() => {
              setTab(k);
              extend(24);
            }}
          >
            {k}
          </button>
        ))}
      </div>
    );
  }
  function promo(pic: string, text: string, href: string) {
    return (
      <a className="promo" href={href}>
        <img src={cover(pic)} alt="" loading="lazy" />
        <h2>
          {text}
          <ArrowUpRight />
        </h2>
      </a>
    );
  }
  function discover() {
    const selection = products.filter(
      (o) => tab === "Tümü" || o.category === tab,
    );
    const today = products.filter((o) => changed(o, now));
    const late = items.filter((o) => o.end && o.end <= day(now + 3 * 86400000));
    const gifts = others.filter((o) =>
      /hediye|ücretsiz|armağan/i.test(o.label + " " + o.title),
    );
    const fresh = items
      .filter((o) => o.firstSeen && now - Date.parse(o.firstSeen) < 86400000)
      .sort((a, b) => Date.parse(b.firstSeen!) - Date.parse(a.firstSeen!));
    const cheap = products.filter((o) => o.price! < 500);
    const back = products.filter(
      (o) => o.restocked && now - Date.parse(o.restocked) < 86400000,
    );
    const following = items.filter(follows);
    return (
      <>
        {home && (
          <div className="row heading homeTitle">
            <h2>İndirimler</h2>
            <a href={shop}>
              Tümünü keşfet <ArrowRight size={17} />
            </a>
          </div>
        )}
        <Cover items={items} />
        <Brands />
        {!!following.length && (
          <Section name="Takip ettiklerin" to={url("favoriler")}>
            {grid(following.slice(0, 8), true)}
          </Section>
        )}
        {!!products.length && (
          <Section
            name="Güncel indirimler"
            to={url("urunler", { kategori: tab === "Tümü" ? "" : tab })}
          >
            {tabs([
              "Tümü",
              ...categories.filter((c) =>
                products.some((i) => i.category === c),
              ),
            ])}
            {grid(selection.slice(0, 8))}
          </Section>
        )}
        {codes.some((o) => o.status !== "unverified") && (
          <Section name="Haftanın kodları" to={url("kodlar")}>
            {grid(
              codes.filter((o) => o.status !== "unverified").slice(0, 6),
              true,
            )}
          </Section>
        )}
        <Section name="Marka kampanyaları" to={url("kampanyalar")}>
          {grid(
            primary.flatMap((b) =>
              others.filter((o) => key(o.brand) === key(b)).slice(0, 1),
            ),
            true,
          )}
        </Section>
        <div className="promos">
          {promo(
            "beauty",
            "Güzellik fırsatları",
            url("kampanyalar", { kategori: "Güzellik" }),
          )}
          {promo(
            "jewels",
            "Aksesuar seçkisi",
            url("markalar", { kategori: "Aksesuar", sec: "1" }),
          )}
        </div>
        {!!today.length && (
          <Section
            name="Bugün fiyatı düşenler"
            to={url("urunler", { zaman: "dusen" })}
          >
            {grid(today.slice(0, 8), true)}
          </Section>
        )}
        {!!late.length && (
          <Section
            name="Kaçırmadan bak"
            to={url("kampanyalar", { zaman: "son" })}
          >
            {grid(late.slice(0, 6), true)}
          </Section>
        )}
        {!!cheap.length && (
          <Section name="500 TL altı" to={url("urunler", { fiyat: "500" })}>
            {grid(cheap.slice(0, 8), true)}
          </Section>
        )}
        {!!back.length && (
          <Section name="Yeniden stokta" to={url("urunler", { zaman: "stok" })}>
            {grid(back.slice(0, 8), true)}
          </Section>
        )}
        {!!gifts.length && (
          <Section
            name="Ücretsiz hediyeler"
            to={url("kampanyalar", { zaman: "hediye" })}
          >
            {grid(gifts.slice(0, 6), true)}
          </Section>
        )}
        {!!fresh.length && (
          <Section
            name="Son 24 saat"
            to={url("kampanyalar", { zaman: "yeni" })}
          >
            {grid(fresh.slice(0, 8), true)}
          </Section>
        )}
        <a className="guide" href={url("avmler")}>
          <MapPin />
          <div>
            <h2>İstanbul rehberi</h2>
            <p>{malls.length} AVM’deki mağazaları keşfet</p>
          </div>
          <ArrowRight />
        </a>
      </>
    );
  }

  function brandRow(b: string) {
    const count = items.filter((o) => matchesBrand(o, b)).length;
    const n = malls.filter((m) =>
      m.brands.some((x) => key(x) === key(b)),
    ).length;
    return (
      <div className="entry" key={b}>
        <a href={url("markalar", { marka: b })}>
          <b>{b}</b>
          <small>
            {[count ? count + " fırsat" : "", n ? n + " AVM" : ""]
              .filter(Boolean)
              .join(" · ") || "Marka"}
          </small>
        </a>
        <button
          aria-label={b + " takibi"}
          aria-pressed={follow.includes(key(b))}
          onClick={() => mark(key(b), true)}
        >
          <Star
            size={19}
            fill={follow.includes(key(b)) ? "currentColor" : "none"}
          />
        </button>
      </div>
    );
  }
  function mallRow(m: Mall) {
    return (
      <a className="entry" key={m.id} href={url("avmler", { avm: m.id })}>
        <div>
          <b>{m.name}</b>
          <small>
            {m.side} · {m.brands.length} marka
          </small>
        </div>
        <ChevronRight size={18} />
      </a>
    );
  }
  function field(placeholder: string) {
    return (
      <label className="find">
        <Search />
        <input
          type="search"
          autoFocus={modal === "search"}
          name="q"
          value={search}
          onChange={(e) => {
            query(e.target.value);
            extend(24);
          }}
          placeholder={placeholder}
          aria-label={placeholder}
        />
        {search && (
          <button type="button" onClick={() => query("")} aria-label="Temizle">
            <X />
          </button>
        )}
      </label>
    );
  }
  function more(n: number) {
    return (
      limit < n && (
        <button className="more" onClick={() => extend(limit + 36)}>
          Daha fazla göster <ChevronDown size={17} />
        </button>
      )
    );
  }
  function directory() {
    const shops = search
      ? mall?.brands || brands
      : curated.filter((b) =>
          (mall?.brands || brands).some((x) => key(x) === key(b)),
        );
    const rows = shops.filter(
      (b) =>
        key(b).includes(key(search)) &&
        (tab !== "Fırsatı olanlar" ||
          items.some((o) => matchesBrand(o, b))),
    );
    const places = malls.filter(
      (m) =>
        (tab === "Tümü" || tab === m.side) &&
        (key(m.name).includes(key(search)) ||
          m.brands.some((b) => key(b).includes(key(search)))),
    );
    return (
      <>
        <div className="heading row">
          <h1>
            {mall?.name ||
              (page === "avmler" ? "İstanbul AVM’leri" : "Markalar")}
          </h1>
          <a href={url(page === "avmler" ? "markalar" : "avmler")}>
            {page === "avmler" ? "Markalar" : "AVM’ler"}{" "}
            <ArrowRight size={17} />
          </a>
        </div>
        {mall && (
          <>
            <p>
              {mall.side} Yakası · {mall.brands.length} marka
              {mall.status !== "ok" ? " · Kısmi liste" : ""}
            </p>
            <div className="actions">
              <a href={mall.url} target="_blank" rel="noreferrer">
                Mağaza rehberi <ArrowUpRight />
              </a>
              {mall.offersUrl && (
                <a href={mall.offersUrl} target="_blank" rel="noreferrer">
                  AVM fırsatları <ArrowUpRight />
                </a>
              )}
            </div>
            <p className="muted">
              Kampanyaların geçerli olduğu şubeleri marka koşullarından kontrol
              et.
            </p>
          </>
        )}
        {field(
          page === "avmler" && !mall ? "AVM veya mağaza ara" : "Marka ara",
        )}
        {page === "avmler" && !mall ? (
          <>
            {tabs(["Tümü", "Anadolu", "Avrupa"])}
            <div className="entries">{places.map(mallRow)}</div>
            {!places.length && <p>Bu aramayla eşleşen AVM bulunamadı.</p>}
          </>
        ) : (
          <>
            {tabs(["Tümü", "Fırsatı olanlar"])}
            <small>
              {rows.length} {search ? "marka" : "öne çıkan marka"}
            </small>
            <div className="entries">{rows.slice(0, limit).map(brandRow)}</div>
            {more(rows.length)}
          </>
        )}
      </>
    );
  }
  function listing() {
    const sort = arg("sirala"),
      cat = arg("kategori"),
      when = arg("zaman");
    const codesOnly = page === "kodlar",
      fav = page === "favoriler";
    const pool =
      page === "urunler"
        ? products
        : codesOnly
          ? codes
          : fav
            ? items.filter((o) => has(o.id) || follows(o))
            : page === "kampanyalar" && !(when || arg("q"))
              ? others
              : items;
    let subset = pool.filter(
      (o) =>
        (!brand || matchesBrand(o, brand)) &&
        (!beymen || !arg("etiket") || (o.store === "Beymen" && key(o.brand) === key(arg("etiket")))) &&
        (!cat || cat === o.category) &&
        (!arg("kanal") || o.channel === arg("kanal")) &&
        (!arg("fiyat") || (o.price && o.price < Number(arg("fiyat")))) &&
        (!arg("oran") || pct(o) >= Number(arg("oran"))) &&
        (!arg("q") || matchesSearch(o, arg("q"))) &&
        (!when ||
          (when === "dusen" && changed(o, now)) ||
          (when === "son" && o.end && o.end <= day(now + 3 * 86400000)) ||
          (when === "yeni" &&
            o.firstSeen &&
            now - Date.parse(o.firstSeen) < 86400000) ||
          (when === "stok" &&
            o.restocked &&
            now - Date.parse(o.restocked) < 86400000) ||
          (when === "hediye" &&
            /hediye|ücretsiz|armağan/i.test(o.label + " " + o.title))) &&
        (!fav ||
          tab === "Tümü" ||
          (tab === "Kaydettiklerim"
            ? has(o.id)
            : follows(o))),
    );
    if (beymen && !sort) {
      const deals = subset.filter((o) => o.kind !== "product");
      const stock = subset.filter((o) => o.kind === "product").sort((a, b) =>
        categories.indexOf(a.category) - categories.indexOf(b.category) ||
        pct(b) - pct(a),
      );
      const mixed = sortMix(stock, (o) => o.brand);
      subset = [...sortMix(mixed, (o) => o.category), ...deals];
    }
    if (sort === "indirim") subset.sort((a, b) => pct(b) - pct(a));
    if (sort === "fiyat")
      subset.sort((a, b) => (a.price ?? Infinity) - (b.price ?? Infinity));
    if (sort === "yeni")
      subset.sort(
        (a, b) =>
          Date.parse(b.firstSeen || b.checked) -
          Date.parse(a.firstSeen || a.checked),
      );
    if (sort === "son" || when === "son")
      subset.sort((a, b) => (a.end || "9999").localeCompare(b.end || "9999"));
    const places = malls.filter((m) =>
      m.brands.some((b) => key(b) === key(brand)),
    );
    const brandLink = Object.entries(feed!.links).find(
      ([k]) => key(k) === key(brand),
    )?.[1];
    const timeLabels: Record<string, string> = {
      dusen: "Bugün fiyatı düşenler",
      yeni: "Son 24 saat",
      son: "Yakında bitiyor",
      hediye: "Hediyeler",
      stok: "Yeniden stokta",
    };
    const titleText = arg("q")
      ? "“" + arg("q") + "”"
      : brand ||
        timeLabels[when] ||
        (fav
          ? "Favoriler"
          : (cat ? cat + " · " : "") +
            (codesOnly
              ? "İndirim kodları"
              : arg("sec")
                ? "Seçki"
                : pages[page]));
    const kinds: Record<string, string> = {
      product: "Ürünler",
      code: "Kodlar",
      offer: "Kampanyalar",
    };
    const options = [...new Set(subset.map((o) => kinds[o.kind]))];
    const pickedRows =
      brand && tab !== "Tümü"
        ? subset.filter((o) => kinds[o.kind] === tab)
        : subset;
    const checked = pickedRows.filter((o) => o.status !== "unverified"),
      other = pickedRows.filter((o) => o.status === "unverified");
    return (
      <>
        <div className="row heading">
          <h1>{titleText}</h1>
          {(brand || arg("q") || when || cat) && (
            <a href={url(page)}>
              Tümü <ArrowRight size={18} />
            </a>
          )}
        </div>
        {brand && (
          <div className="actions">
            <button onClick={() => mark(key(brand), true)}>
              {follow.includes(key(brand)) ? (
                <>
                  <Check /> Takip ediliyor
                </>
              ) : (
                <>
                  <Star /> Takip et
                </>
              )}
            </button>
            {brandLink && !localMode.includes(brand) && (
              <a href={brandLink} target="_blank" rel="noreferrer">
                {beymen ? "Beymen Outlet" : "Mağazaya git"} <ArrowUpRight />
              </a>
            )}
          </div>
        )}
        {fav && (
          <>
            {tabs(["Tümü", "Kaydettiklerim", "Takip ettiklerim"])}
            {!!follow.length && tab !== "Kaydettiklerim" && (
              <div className="entries">
                {brands.filter((b) => follow.includes(key(b))).map(brandRow)}
              </div>
            )}
          </>
        )}
        {beymen && (labels.length > 0 || arg("etiket")) && (
          <div className="storeFilters">
            {([
              ["etiket", "Ürün markası", "Tüm markalar", labels],
              ["kategori", "Kategori", "Tüm kategoriler", storeCategories],
            ] as const).map(([id, name, placeholder, options]) => (
                <label key={id}>
                  {name} · {options.length}
                  <select
                    aria-label={name}
                    value={arg(id)}
                    onChange={(e) => {
                      const next = new URL(location.href);
                      if (e.target.value) next.searchParams.set(id, e.target.value);
                      else next.searchParams.delete(id);
                      if (id === "etiket") next.searchParams.delete("kategori");
                      location.assign(next);
                    }}
                  >
                    <option value="">{placeholder}</option>
                    {arg(id) && !options.includes(arg(id)) && <option>{arg(id)}</option>}
                    {options.map((label) => <option key={label}>{label}</option>)}
                  </select>
                </label>
            ))}
          </div>
        )}
        <div className="row tools">
          <span>
            {pickedRows.length} {page === "urunler" || tab === "Ürünler" || (beymen && arg("etiket")) ? "ürün" : "fırsat"}
          </span>
          <button onClick={() => show("filter")}>
            <SlidersHorizontal size={17} /> Filtrele ve sırala
          </button>
        </div>
        {["kategori", "kanal", "fiyat", "oran", "sirala", "etiket"].some((x) =>
          arg(x),
        ) && (
          <a
            className="clear"
            href={url(page, { marka: brand, q: arg("q"), sec: arg("sec") })}
          >
            Filtreleri kaldır <X size={14} />
          </a>
        )}
        {brand && !beymen && (
          <div className="brandFilters">
            {primary.map((b) => (
              <a
                key={b}
                aria-current={key(brand) === key(b) ? "page" : undefined}
                href={url("markalar", { marka: b })}
              >
                {b}
              </a>
            ))}
          </div>
        )}
        {brand && options.length > 1 && tabs(["Tümü", ...options])}
        {grid(checked.slice(0, limit))}
        {more(checked.length)}
        {!!other.length && (
          <Section name="Henüz doğrulanmadı">{grid(other)}</Section>
        )}
        {!subset.length && (
          <div className="empty">
            {fav ? <Heart /> : <Tag />}
            <h3>
              {fav
                ? "Burada henüz bir şey yok"
                : "Güncel bir eşleşme bulunamadı"}
            </h3>
            <p>
              {fav
                ? "Ürünleri kalple kaydet, beğendiğin markaları yıldızla takip et."
                : brand
                  ? "Bu markada şu an gösterebileceğimiz doğrulanmış bir fırsat yok."
                  : "Aramanı veya filtrelerini değiştirerek tekrar dene."}
            </p>
            <a className="primary" href={shop}>
              Keşfet <ArrowRight />
            </a>
          </div>
        )}
        {!!places.length && (
          <Section name="Bu markanın mağazaları">
            <p className="muted">
              Mağazaların kampanyaya katılımı değişebilir.
            </p>
            <div className="entries">{places.map(mallRow)}</div>
          </Section>
        )}
        {fav && (
          <p className="muted">
            Favorilerin bu cihazda saklanır. Süresi dolan fırsatlar gizlenir.
          </p>
        )}
      </>
    );
  }
  function filters() {
    const picklist = (
      text: string,
      id: string,
      opts: string[],
      labels?: string[],
    ) => (
      <label>
        {text}
        <select name={id} defaultValue={arg(id)}>
          <option value="">{id === "sirala" ? "Önerilen" : "Tümü"}</option>
          {opts.map((o, i) => (
            <option value={o} key={o}>
              {labels?.[i] || o}
            </option>
          ))}
        </select>
      </label>
    );
    return (
      <form className="filters pad" method="get" action={url(page)}>
        <h2>Filtrele ve sırala</h2>
        {["q", "zaman", "sec"].map(
          (k) =>
            arg(k) && <input key={k} type="hidden" name={k} value={arg(k)} />,
        )}
        {picklist(
          "Sıralama",
          "sirala",
          page === "urunler" || beymen ? ["indirim", "fiyat", "yeni", "son"] : ["yeni", "son"],
          page === "urunler" || beymen
            ? ["En yüksek indirim", "En düşük fiyat", "En yeniler", "Yakında bitecekler"]
            : ["En yeniler", "Yakında bitecekler"],
        )}
        {picklist("Kategori", "kategori", availableCategories)}
        {beymen && picklist("Beymen’deki marka", "etiket", labels)}
        {picklist(
          "Marka",
          "marka",
          all([...items.flatMap(storesOf), ...(brand ? [brand] : [])]),
        )}
        {(page === "urunler" || beymen) && (
          <>
            {picklist(
              "Fiyat sınırı",
              "fiyat",
              ["500", "1000", "2000", "5000"],
              [
                "500 TL altı",
                "1.000 TL altı",
                "2.000 TL altı",
                "5.000 TL altı",
              ],
            )}
            {picklist(
              "En az indirim",
              "oran",
              ["20", "30", "40", "50", "60"],
              ["%20", "%30", "%40", "%50", "%60"],
            )}
          </>
        )}
        {picklist(
          "Geçerli olduğu yer",
          "kanal",
          all(items.map((o) => o.channel)),
        )}
        <div className="row">
          <a href={url(page, beymen ? { marka: brand } : {})}>Temizle</a>
          <button className="primary">
            Sonuçları göster <ArrowRight />
          </button>
        </div>
      </form>
    );
  }
  function access(o: Item) {
    const product = o.kind === "product";
    const label = product ? "Ürün" : "Kampanya";
    const name = o.title.toLowerCase().startsWith(o.brand.toLowerCase())
      ? o.title
      : o.brand + " " + o.title;
    const phrase = o.sku
      ? storeOf(o) + " " + o.sku + " " + name
      : name;
    return (
      <div className="access">
        <div className="row">
          <strong>{o.sku ? "Ürün kodu" : label + " adı"}</strong>
          <button
            onClick={() => copy(o.sku || name)}
            aria-label={
              o.sku ? "Ürün kodunu kopyala" : label + " adını kopyala"
            }
          >
            {o.sku || "Kopyala"} <Copy size={15} />
          </button>
        </div>
        <p>
          {preferCode(o)
            ? storeOf(o) === "Beymen"
              ? "Beymen bazen tarayıcıdan erişimi sınırlıyor. " +
                (o.sku ? "Kodu" : "Adı") +
                " uygulamadaki arama alanına yapıştır."
              : "Mağaza sayfası açılmıyorsa " +
                (o.sku ? "kodu" : "adı") +
                " mağazanın arama alanına yapıştır."
            : "Bağlantı açılmazsa " +
              (o.sku ? "kodu" : "adı") +
              " kopyalayıp mağazada ara."}
        </p>
        <div className="assist">
          {preferCode(o) && (
            <a
              href={o.shopUrl || o.url}
              rel="noopener noreferrer"
              target="_blank"
            >
              {storeOf(o)} sitesine git <ArrowUpRight size={15} />
            </a>
          )}
          <a
            href={
              "https://www.google.com/search?q=" + encodeURIComponent(phrase)
            }
            target="_blank"
            rel="noreferrer"
          >
            <Search size={15} /> Web’de ara
          </a>
        </div>
        {storeOf(o) !== "Beymen" && (
          <button
            className="toggleShop"
            aria-pressed={localMode.includes(o.brand)}
            onClick={() => switchShop(o.brand, !localMode.includes(o.brand))}
          >
            {localMode.includes(o.brand)
              ? "Doğrudan bağlantıyı geri getir"
              : "Mağaza açılmadı · Kopyalamayı öne al"}
          </button>
        )}
      </div>
    );
  }
  function preferCode(o: Item) {
    return storeOf(o) === "Beymen" || localMode.includes(o.brand);
  }
  function detail(o: Item) {
    const p = o.kind === "product";
    return (
      <>
        {p && <ProductGallery key={o.id} item={o} />}
        <div className="pad detail">
          <a className="by" href={url("markalar", { marka: displayBrand(o) })}>
            {displayBrand(o)} <ChevronRight size={14} />
          </a>
          {o.store && (
            <a className="by retailer" href={url("markalar", { marka: o.store })}>
              {o.store}’de <ChevronRight size={14} />
            </a>
          )}
          <h2>{fmt(o.title)}</h2>
          {p && (
            <>
              {price(o)}
              <div className="saving">
                {money(+(o.old! - o.price!).toFixed(2))} tasarruf
              </div>
            </>
          )}
          {o.details && <p>{o.details}</p>}
          {o.fabric && <div className="fabric">{o.fabric}</div>}
          {access(o)}
          {o.code && (
            <div className="copybox">
              {copyBtn(o)}
              <small>
                {o.status === "unverified"
                  ? "Henüz doğrulanmadı"
                  : o.status === "verified"
                    ? "Doğrulandı"
                    : "Marka duyurdu · Sepette kontrol et"}
              </small>
            </div>
          )}
          <dl>
            {[
              ["Geçerlilik", o.channel],
              [o.endTime ? "Bitiş" : "Son gün", deadline(o)],
              ["Renk", o.color],
              ["Bedenler", o.sizes?.join(" · ")],
              ["Son kontrol", date(o.checked, true)],
            ].map(([k, v]) =>
              v ? (
                <div className="row" key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ) : null,
            )}
          </dl>
          {o.history && o.history.length > 1 && (
            <details>
              <summary>Fiyat geçmişi</summary>
              {o.history.slice(-8).map((x, i) => (
                <div className="row" key={i}>
                  {date(x.date)} <b>{money(x.price)}</b>
                </div>
              ))}
            </details>
          )}
          <div className="bottom">
            {preferCode(o) ? (
              <button
                className="primary copyShop"
                onClick={() => copy(o.sku || o.title)}
              >
                {o.sku
                  ? "Ürün kodunu kopyala"
                  : p
                    ? "Ürün adını kopyala"
                    : "Kampanya adını kopyala"}{" "}
                <Copy size={18} />
              </button>
            ) : (
              <a
                href={o.shopUrl || o.url}
                className="primary"
                target="_blank"
                rel="noreferrer"
              >
                {o.shopUrl
                  ? "Ürünleri gör"
                  : p
                    ? "Ürünü incele"
                    : o.code
                      ? "Mağazaya git"
                      : /üye|kulüp|katıl|club/i.test(o.title)
                        ? "Nasıl alınır?"
                        : "Koşulları gör"}{" "}
                <ArrowUpRight />
              </a>
            )}
            {heart(o)}
            <button
              aria-label="Paylaş"
              className="round"
              onClick={() =>
                navigator.share
                  ? navigator
                      .share({ title: o.title, url: location.href })
                      .catch(() => {})
                  : copy(location.href)
              }
            >
              <Share2 />
            </button>
          </div>
        </div>
      </>
    );
  }
  const current = page === "avmler" ? "markalar" : page;
  const navlink = (k: string, i: number) => {
    const Icon = icons[i];
    return (
      <a
        key={k}
        href={url(k)}
        aria-current={current === k ? "page" : undefined}
      >
        <Icon />
        <span>{k === "markalar" ? "Mağazalar" : pages[k]}</span>
      </a>
    );
  };
  const find = (b: string) => key(b).includes(key(search));
  return (
    <>
      <header>
        <div className="wrap top">
          <button
            aria-label="Menü"
            onClick={() => show("menu")}
            className="menu"
          >
            <Menu />
          </button>
          <Mast />
          <nav>
            {["", "urunler", "kodlar", "kampanyalar", "markalar", "avmler"].map(
              (k) => (
                <a
                  key={k}
                  href={url(k)}
                  aria-current={page === k ? "page" : undefined}
                >
                  {pages[k]}
                </a>
              ),
            )}
          </nav>
          {searchBar(false)}
          <div className="utils">
            <button
              aria-label="Ara"
              onClick={() => {
                query("");
                show("search");
              }}
            >
              <Search />
            </button>
            <a href={url("favoriler")} aria-label="Favoriler">
              <Heart fill={saved.length ? "currentColor" : "none"} />
            </a>
          </div>
        </div>
      </header>
      <main className={"wrap " + (page ? "inner" : "")}>
        {page !== "avmler" &&
          (page !== "markalar" || !!brand || !!arg("sec")) &&
          searchBar(true)}
        {(!navigator.onLine ||
          failed ||
          now - Date.parse(feed?.updated || "") > 8 * 3600000) &&
          feed && (
            <div className="warn">
              Güncelleme alınamadı. Son kaydedilen seçki gösteriliyor.
            </div>
          )}
        {!feed ? (
          failed ? (
            <button className="more" onClick={() => location.reload()}>
              Seçki yüklenemedi. Tekrar dene
            </button>
          ) : (
            <div className="loading">VİTRİN</div>
          )
        ) : !page ? (
          discover()
        ) : (page === "markalar" && !brand && !arg("sec")) ||
          page === "avmler" ? (
          directory()
        ) : (
          listing()
        )}
      </main>
      <footer className="wrap">
        <a href={base}>VİTRİN</a>
        <span>{feed && "Son tarama · " + date(feed.updated, true)}</span>
      </footer>
      <nav className="dock">{nav.map(navlink)}</nav>
      {(modal || (picked && feed)) && (
        <Sheet
          key={modal || picked}
          close={close}
          label={selected?.title || "Menü"}
        >
          {modal === "menu" ? (
            <div className="pad menuItems">
              <Mast />
              {Object.keys(pages).map((k) => (
                <a href={url(k)} key={k}>
                  {pages[k]} <ArrowRight />
                </a>
              ))}
            </div>
          ) : modal === "filter" ? (
            filters()
          ) : modal === "search" ? (
            <div className="pad">
              <h2>Ara</h2>
              <form
                action={url("kampanyalar")}
                onSubmit={(e) => {
                  const exact = brands.find((b) => key(b) === key(search)),
                    place = malls.find(
                      (m) =>
                        key(m.name) === key(search) || m.id === key(search),
                    );
                  if (exact || place) {
                    e.preventDefault();
                    location.href = place
                      ? url("avmler", { avm: place.id })
                      : url("markalar", { marka: exact! });
                  }
                }}
              >
                {field("Ürün, marka, AVM veya kod")}
              </form>
              {search && (
                <a className="result" href={url("kampanyalar", { q: search })}>
                  “{search}” için tüm fırsatlar <ArrowRight size={17} />
                </a>
              )}
              <div>
                {(search ? brands.filter(find) : primary)
                  .slice(0, 5)
                  .map(brandRow)}
                {search &&
                  malls
                    .filter((m) => find(m.name))
                    .slice(0, 3)
                    .map(mallRow)}
              </div>
              {search &&
                grid(
                  items
                    .filter((o) => matchesSearch(o, search))
                    .slice(0, 4),
                )}
            </div>
          ) : selected ? (
            detail(selected)
          ) : (
            <div className="pad">
              <h2>Fırsat güncel değil</h2>
              <a href={shop}>Yeni fırsatları keşfet</a>
            </div>
          )}
          {toast && (
            <div role="status" className="toast">
              {toast}
            </div>
          )}
        </Sheet>
      )}
      {!picked && !modal && toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
if (import.meta.env.PROD && "serviceWorker" in navigator)
  navigator.serviceWorker.register(base + "sw.js").catch(() => {});
