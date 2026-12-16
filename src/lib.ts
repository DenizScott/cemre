import priority from "../data/priority.json" with { type: "json" };

export type Item = {
  id: string;
  kind: "product" | "code" | "offer";
  brand: string;
  store?: string;
  alsoAt?: string[];
  title: string;
  details?: string;
  url: string;
  shopUrl?: string;
  category: string;
  checked: string;
  price?: number;
  old?: number;
  history?: { date: string; price: number }[];
  code?: string;
  sku?: string;
  fabric?: string;
  views?: string[];
  image?: string;
  thumb?: string;
  label?: string;
  channel: string;
  start?: string;
  end?: string;
  endTime?: string;
  color?: string;
  sizes?: string[];
  status?: string;
  firstSeen?: string;
  restocked?: string;
};
export type Mall = {
  id: string;
  name: string;
  side: string;
  url: string;
  offersUrl?: string;
  brands: string[];
  checked: string;
  status: string;
};
export type Feed = {
  items: Item[];
  malls: Mall[];
  links: Record<string, string>;
  updated: string;
};
export const base = "/cemre/",
  shop = base + "indirimler/";
export const pages: Record<string, string> = {
  "": "Keşfet",
  urunler: "Ürünler",
  kodlar: "Kodlar",
  markalar: "Markalar",
  avmler: "AVM’ler",
  favoriler: "Favoriler",
  kampanyalar: "Kampanyalar",
};
export const key = (s: string) =>
  s
    .toLocaleLowerCase("tr")
    .replaceAll("ı", "i")
    .normalize("NFD")
    .replace(/[^a-z0-9]/g, "")
    .replaceAll("pullandbear", "pullbear")
    .replaceAll("stadivarius", "stradivarius")
    .replace(/^emar/, "emaar");
export const primary = Object.keys(priority);
export const storeOf = (o: Item) => o.store || o.brand;
export const storesOf = (o: Item) =>
  o.store && o.store !== o.brand ? [o.store, o.brand] : [o.brand, ...(o.alsoAt || [])];
export const matchesBrand = (o: Item, brand: string) =>
  storesOf(o).some((name) => key(name) === key(brand));
export function matchesSearch(o: Item, search: string) {
  const text = key([...storesOf(o), o.title, o.details, o.code, o.sku, o.category, o.color].join(" "));
  return text.includes(key(search)) ||
    search.trim().split(/\s+/).every((word) => text.includes(key(word)));
}
export const deadline = (o: Item) =>
  o.end && (o.endTime ? date(o.end) + " " + o.endTime : date(o.end));
export function pct(o: Item) {
  if (!o.old || !o.price) return 0;
  const percent = ((o.old - o.price) * 100) / o.old;
  // Zara Türkiye displays whole percentage points without rounding up.
  return o.brand === "Zara" ? Math.floor(percent) : Math.round(percent);
}
export const money = (n: number) =>
  n.toLocaleString("tr-TR", {
    minimumFractionDigits: Number.isInteger(n) ? 0 : 2,
    maximumFractionDigits: 2,
  }) + " TL";
export const date = (s: string, clock = false) =>
  new Date(s).toLocaleString("tr-TR", {
    timeZone: "Europe/Istanbul",
    day: "numeric",
    month: "long",
    ...(clock ? { hour: "2-digit", minute: "2-digit" } : {}),
  });
export const day = (n: number) =>
  new Date(n + 10800000).toISOString().slice(0, 10);
export const active = (o: Item, now: number) =>
  (!o.end || o.end >= day(now)) &&
  (!o.endTime || now < Date.parse(o.end + "T" + o.endTime + ":00+03:00")) &&
  (!o.start || o.start <= day(now)) &&
  now - Date.parse(o.checked) <
    (o.kind === "product" ? 36 : o.end ? 168 : 72) * 3600000;
export const changed = (o: Item, now: number) => {
  const h = o.history || [];
  return h.some(
    (x, i) =>
      i > 0 && x.price < h[i - 1].price && x.date.slice(0, 10) === day(now),
  );
};
export function read(k: string): string[] {
  try {
    return JSON.parse(localStorage.getItem("vitrin." + k) || "[]");
  } catch {
    return [];
  }
}
export function url(page = "", params: Record<string, string> = {}) {
  const search = new URLSearchParams(
    Object.entries(params).filter(([, v]) => !!v),
  ).toString();
  return shop + (page ? page + "/" : "") + (search ? "?" + search : "");
}
export const categories = ["Moda", "Güzellik", "Aksesuar", "Ayakkabı", "Ev", "Yaşam", "Çocuk", "Elektronik"];
export function sortMix(rows: Item[], group: (o: Item) => string = storeOf) {
  const map = new Map<string, Item[]>();
  for (const x of rows) {
    const name = group(x);
    if (!map.has(name)) map.set(name, []);
    map.get(name)!.push(x);
  }
  return [...map.values()]
    .flatMap((g, b) => g.map((o, i) => ({ o, i, b })))
    .sort((a, b) => a.i - b.i || a.b - b.b)
    .map(({ o }) => o);
}
