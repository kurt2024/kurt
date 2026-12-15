import threading
import urllib.parse
import urllib.request
import json
import random
import webbrowser
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.animation import Animation
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFillRoundFlatIconButton, MDIconButton, MDFlatButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.chip import MDChip
from kivymd.uix.spinner import MDSpinner
from kivymd.uix.dialog import MDDialog
from kivymd.toast import toast


class AnimatedBackground(Widget):
    """Arka planda akıcı hareket eden bilimsel ağ ve partikül animasyonu."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.particles = []
        self.num_particles = 18
        for _ in range(self.num_particles):
            self.particles.append({
                'x': random.uniform(0, Window.width),
                'y': random.uniform(0, Window.height),
                'vx': random.uniform(-0.6, 0.6),
                'vy': random.uniform(-0.6, 0.6),
                'r': random.uniform(dp(2), dp(5)),
                'alpha': random.uniform(0.15, 0.45)
            })
        Clock.schedule_interval(self.update_animation, 1.0 / 30.0)

    def update_animation(self, dt):
        self.canvas.clear()
        w, h = self.width, self.height
        if w == 0 or h == 0:
            return

        with self.canvas:
            # Koyu lacivert/gece mavisi modern arka plan
            Color(0.05, 0.07, 0.12, 1)
            Rectangle(pos=self.pos, size=self.size)

            # Partikülleri güncelle ve çiz
            for i, p in enumerate(self.particles):
                p['x'] += p['vx']
                p['y'] += p['vy']

                if p['x'] < 0 or p['x'] > w:
                    p['vx'] *= -1
                if p['y'] < 0 or p['y'] > h:
                    p['vy'] *= -1

                Color(0.22, 0.74, 0.97, p['alpha'])
                Ellipse(pos=(p['x'] - p['r'], p['y'] - p['r']), size=(p['r'] * 2, p['r'] * 2))

                # Yakın partiküller arasına ince bağlantı çizgileri çiz
                for j in range(i + 1, len(self.particles)):
                    p2 = self.particles[j]
                    dist = ((p['x'] - p2['x']) ** 2 + (p['y'] - p2['y']) ** 2) ** 0.5
                    if dist < dp(120):
                        line_alpha = (1 - dist / dp(120)) * 0.22
                        Color(0.22, 0.74, 0.97, line_alpha)
                        Line(points=[p['x'], p['y'], p2['x'], p2['y']], width=1)


class MAKALEARA(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.search_history = []
        self.selected_sources = {
            'PUBMED': True,
            'DERGİPARK': True,
            'GOOGLE AKADEMİK': True,
            'SCİENCEDİRECT': False,
            'RESEARCHGATE': False
        }
        self.dialog = None

    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "LightBlue"
        self.theme_cls.accent_palette = "Amber"

        # Masaüstünde test ederken mobil ekran oranında açılması için (Android'de tam ekran olur)
        if Window.width > 600:
            Window.size = (410, 760)

        root = FloatLayout()

        # 1. Dinamik Animasyonlu Arka Plan
        self.bg_widget = AnimatedBackground()
        root.add_widget(self.bg_widget)

        # 2. Ana İçerik Düzeni
        main_box = MDBoxLayout(orientation='vertical')

        # Üst Bar (Header)
        header = MDBoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(58),
            padding=[dp(16), dp(8), dp(12), dp(8)],
            md_bg_color=(0.07, 0.10, 0.17, 0.88)
        )
        title_box = MDBoxLayout(orientation='vertical')
        title_lbl = MDLabel(
            text="MAKALE TARA PRO",
            font_style="H6",
            bold=True,
            theme_text_color="Custom",
            text_color=(0.22, 0.74, 0.97, 1)
        )
        sub_lbl = MDLabel(
            text="Akademik Literatür & Hızlı Erişim Portalı",
            font_style="Caption",
            theme_text_color="Secondary"
        )
        title_box.add_widget(title_lbl)
        title_box.add_widget(sub_lbl)

        exit_btn = MDIconButton(
            icon="power",
            theme_text_color="Custom",
            text_color=(0.95, 0.35, 0.35, 1),
            on_press=self.confirm_exit
        )
        header.add_widget(title_box)
        header.add_widget(exit_btn)
        main_box.add_widget(header)

        # Alt Sekmeli Navigasyon (Mobil Uyumlu)
        self.bottom_nav = MDBottomNavigation(
            panel_color=(0.07, 0.10, 0.17, 0.95),
            selected_color_background=(0.22, 0.74, 0.97, 0.18),
            text_color_active=(0.22, 0.74, 0.97, 1)
        )

        # --- SEKME 1: MAKALE ARAMA ---
        tab_search = MDBottomNavigationItem(
            name='screen_search',
            text='Makale Tara',
            icon='file-search-outline'
        )
        tab_search.add_widget(self.build_search_tab())
        self.bottom_nav.add_widget(tab_search)

        # --- SEKME 2: HIZLI ERİŞİM PORTALLARI ---
        tab_links = MDBottomNavigationItem(
            name='screen_links',
            text='Hızlı Erişim',
            icon='apps'
        )
        tab_links.add_widget(self.build_quick_links_tab())
        self.bottom_nav.add_widget(tab_links)

        # --- SEKME 3: GEÇMİŞ & SOSYAL ---
        tab_profile = MDBottomNavigationItem(
            name='screen_profile',
            text='Geçmiş & İletişim',
            icon='history'
        )
        tab_profile.add_widget(self.build_history_tab())
        self.bottom_nav.add_widget(tab_profile)

        main_box.add_widget(self.bottom_nav)
        root.add_widget(main_box)
        return root

    def build_search_tab(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))

        # Arama Kartı
        search_card = MDCard(
            orientation='vertical',
            padding=dp(14),
            spacing=dp(10),
            radius=[dp(16)],
            md_bg_color=(0.10, 0.14, 0.23, 0.85),
            size_hint_y=None,
            height=dp(215),
            elevation=2
        )

        self.search_input = MDTextField(
            hint_text="Anahtar kelime girin (Örn: malnütrisyon, sepsis, ketojenik...)",
            mode="rectangle",
            icon_right="magnify",
            multiline=False,
            on_text_validate=self.start_search
        )
        search_card.add_widget(self.search_input)

        # Kaynak Seçim Çipleri (Yatay Kaydırılabilir)
        chip_scroll = ScrollView(size_hint_y=None, height=dp(42), do_scroll_y=False)
        chip_box = MDBoxLayout(orientation='horizontal', spacing=dp(6), size_hint_x=None)
        chip_box.bind(minimum_width=chip_box.setter('width'))

        for src_name, is_active in self.selected_sources.items():
            chip = MDChip(
                text=src_name,
                active=is_active,
                check=True,
                md_bg_color=(0.16, 0.22, 0.35, 1) if not is_active else (0.14, 0.45, 0.65, 1),
            )
            chip.bind(on_press=lambda inst, s=src_name: self.toggle_source(inst, s))
            chip_box.add_widget(chip)

        chip_scroll.add_widget(chip_box)
        search_card.add_widget(chip_scroll)

        # Butonlar Satırı
        btn_row = MDBoxLayout(orientation='horizontal', spacing=dp(8), size_hint_y=None, height=dp(44))

        btn_live = MDFillRoundFlatIconButton(
            text="Canlı Özet Getir",
            icon="radar",
            size_hint_x=0.55,
            md_bg_color=(0.12, 0.58, 0.85, 1),
            on_press=self.fetch_live_pubmed
        )

        btn_web = MDFillRoundFlatIconButton(
            text="Tarayıcıda Aç",
            icon="open-in-new",
            size_hint_x=0.45,
            md_bg_color=(0.20, 0.65, 0.45, 1),
            on_press=self.search_articles_in_browser
        )

        btn_row.add_widget(btn_live)
        btn_row.add_widget(btn_web)
        search_card.add_widget(btn_row)

        layout.add_widget(search_card)

        # Yükleniyor Göstergesi & Durum Etiketi
        status_row = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(28), spacing=dp(8))
        self.spinner = MDSpinner(size_hint=(None, None), size=(dp(20), dp(20)), active=False)
        self.status_label = MDLabel(
            text="Sonuçlar burada listelenir (PubMed Canlı API destekli)",
            font_style="Caption",
            theme_text_color="Secondary"
        )
        status_row.add_widget(self.spinner)
        status_row.add_widget(self.status_label)
        layout.add_widget(status_row)

        # Kaydırılabilir Canlı Sonuç Listesi
        self.scrollview = ScrollView()
        self.article_list = MDBoxLayout(
            orientation='vertical',
            spacing=dp(10),
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(16)]
        )
        self.article_list.bind(minimum_height=self.article_list.setter('height'))
        self.scrollview.add_widget(self.article_list)
        layout.add_widget(self.scrollview)

        return layout

    def build_quick_links_tab(self):
        scroll = ScrollView()
        layout = MDBoxLayout(
            orientation='vertical',
            padding=dp(16),
            spacing=dp(12),
            size_hint_y=None
        )
        layout.bind(minimum_height=layout.setter('height'))

        header_lbl = MDLabel(
            text="Kurumsal & Günlük Kısayollar",
            font_style="Subtitle1",
            bold=True,
            size_hint_y=None,
            height=dp(30)
        )
        layout.add_widget(header_lbl)

        quick_items = [
            ("Kdz. Ereğli Devlet Hastanesi", "Hastane duyuruları, nöbet ve personel portalı", "hospital-building", (0.85, 0.25, 0.30, 1), "https://karadenizereglidh.saglik.gov.tr/"),
            ("Kastamonu Üni. SBF", "Sağlık Bilimleri Fakültesi akademik duyurular", "school", (0.20, 0.55, 0.90, 1), "https://sbf.kastamonu.edu.tr/"),
            ("e-Devlet Kapısı", "Resmi işlemler, belgeler ve kamu hizmetleri", "shield-account", (0.80, 0.15, 0.20, 1), "https://www.turkiye.gov.tr/"),
            ("Teknoloji & Yapay Zeka", "ShiftDelete AI ve güncel teknoloji haberleri", "robot-outline", (0.55, 0.35, 0.85, 1), "https://shiftdelete.net/yapay-zeka"),
            ("Epey Samsung Karşılaştırma", "Güncel Samsung akıllı telefon özellikleri ve fiyatları", "cellphone-android", (0.15, 0.65, 0.55, 1), "https://www.epey.com/akilli-telefonlar/e/YToyOntzOjU6Im1hcmthIjthOjE6e2k6MDtzOjE6IjEiO31zOjQ6Im96ZWwiO2E6MTp7aTowO3M6Nzoic2F0aXN0YSI7fX1fTjs=/"),
        ]

        for title, desc, icon_name, color, url in quick_items:
            card = MDCard(
                orientation='horizontal',
                padding=dp(14),
                spacing=dp(14),
                radius=[dp(14)],
                md_bg_color=(0.10, 0.14, 0.23, 0.88),
                size_hint_y=None,
                height=dp(76),
                ripple_behavior=True,
                on_press=lambda inst, u=url: self.open_url(u)
            )
            icon_btn = MDIconButton(
                icon=icon_name,
                theme_text_color="Custom",
                text_color=color,
                pos_hint={'center_y': 0.5}
            )
            text_box = MDBoxLayout(orientation='vertical', pos_hint={'center_y': 0.5})
            text_box.add_widget(MDLabel(text=title, font_style="Subtitle2", bold=True))
            text_box.add_widget(MDLabel(text=desc, font_style="Caption", theme_text_color="Secondary"))

            arrow = MDIconButton(icon="chevron-right", pos_hint={'center_y': 0.5})

            card.add_widget(icon_btn)
            card.add_widget(text_box)
            card.add_widget(arrow)
            layout.add_widget(card)

        scroll.add_widget(layout)
        return scroll

    def build_history_tab(self):
        layout = MDBoxLayout(orientation='vertical', padding=dp(16), spacing=dp(12))

        # Sosyal Medya Kartı
        social_card = MDCard(
            orientation='vertical',
            padding=dp(14),
            spacing=dp(10),
            radius=[dp(14)],
            md_bg_color=(0.10, 0.14, 0.23, 0.88),
            size_hint_y=None,
            height=dp(115)
        )
        social_card.add_widget(MDLabel(
            text="Sosyal Medya & Kanal Bağlantıları",
            font_style="Subtitle2",
            bold=True,
            size_hint_y=None,
            height=dp(24)
        ))

        social_row = MDBoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(48))

        btn_yt = MDFillRoundFlatIconButton(
            text="YouTube",
            icon="youtube",
            md_bg_color=(0.85, 0.15, 0.15, 1),
            on_press=lambda x: self.open_url("https://www.youtube.com/channel/UCDrORcZhtyUQzzqWnjKUFiQ")
        )
        btn_ig = MDFillRoundFlatIconButton(
            text="Instagram",
            icon="instagram",
            md_bg_color=(0.75, 0.20, 0.55, 1),
            on_press=lambda x: self.open_url("https://www.instagram.com/_fikret_kurt/")
        )
        btn_fb = MDFillRoundFlatIconButton(
            text="Facebook",
            icon="facebook",
            md_bg_color=(0.18, 0.42, 0.85, 1),
            on_press=lambda x: self.open_url("https://www.facebook.com/belengaz2009?locale=tr_TR")
        )

        social_row.add_widget(btn_yt)
        social_row.add_widget(btn_ig)
        social_row.add_widget(btn_fb)
        social_card.add_widget(social_row)
        layout.add_widget(social_card)

        # Arama Geçmişi Başlığı
        hist_header = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(32))
        hist_header.add_widget(MDLabel(text="Son Arama Geçmişi", font_style="Subtitle2", bold=True))
        clear_btn = MDFlatButton(text="Temizle", on_press=self.clear_history)
        hist_header.add_widget(clear_btn)
        layout.add_widget(hist_header)

        self.history_scroll = ScrollView()
        self.history_list = MDBoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None)
        self.history_list.bind(minimum_height=self.history_list.setter('height'))
        self.history_scroll.add_widget(self.history_list)
        layout.add_widget(self.history_scroll)

        return layout

    def toggle_source(self, chip_instance, source_name):
        current = self.selected_sources[source_name]
        self.selected_sources[source_name] = not current
        chip_instance.md_bg_color = (0.14, 0.45, 0.65, 1) if not current else (0.16, 0.22, 0.35, 1)

    def start_search(self, instance):
        self.fetch_live_pubmed(instance)

    def add_to_history(self, keyword):
        now_str = datetime.now().strftime("%H:%M")
        entry = (keyword, now_str)
        self.search_history.insert(0, entry)
        self.refresh_history_ui()

    def refresh_history_ui(self):
        self.history_list.clear_widgets()
        for kw, tm in self.search_history[:15]:
            card = MDCard(
                orientation='horizontal',
                padding=[dp(12), dp(8)],
                radius=[dp(10)],
                md_bg_color=(0.12, 0.16, 0.26, 0.85),
                size_hint_y=None,
                height=dp(48),
                ripple_behavior=True,
                on_press=lambda inst, k=kw: self.re_search_from_history(k)
            )
            card.add_widget(MDLabel(text=f"🔍 {kw}", font_style="Body2"))
            card.add_widget(MDLabel(text=tm, font_style="Caption", halign="right", theme_text_color="Secondary"))
            self.history_list.add_widget(card)

    def re_search_from_history(self, keyword):
        self.search_input.text = keyword
        self.bottom_nav.switch_tab('screen_search')
        self.fetch_live_pubmed(None)

    def clear_history(self, instance):
        self.search_history.clear()
        self.history_list.clear_widgets()
        toast("Arama geçmişi temizlendi")

    def search_articles_in_browser(self, instance):
        keyword = self.search_input.text.strip()
        if not keyword:
            toast("Lütfen önce bir arama kelimesi girin!")
            return

        self.add_to_history(keyword)
        encoded = urllib.parse.quote(keyword)

        sources_map = {
            'PUBMED': f'https://pubmed.ncbi.nlm.nih.gov/?term={encoded}&filter=datesearch.y_5',
            'DERGİPARK': f'https://dergipark.org.tr/tr/search?q={encoded}&section=articles',
            'SCİENCEDİRECT': f'https://www.sciencedirect.com/search?qs={encoded}',
            'GOOGLE AKADEMİK': f'https://scholar.google.com/scholar?hl=tr&as_sdt=0%2C5&q={encoded}&btnG=',
            'RESEARCHGATE': f'https://www.researchgate.net/search.Search.html?query={encoded}&type=publication'
        }

        opened_count = 0
        for name, active in self.selected_sources.items():
            if active and name in sources_map:
                webbrowser.open(sources_map[name])
                opened_count += 1

        if opened_count == 0:
            toast("En az bir akademik kaynak seçmelisiniz!")
        else:
            toast(f"{opened_count} akademik kaynak tarayıcıda açılıyor...")

    def fetch_live_pubmed(self, instance):
        keyword = self.search_input.text.strip()
        if not keyword:
            toast("Aranacak kelimeyi yazın!")
            return

        self.add_to_history(keyword)
        self.spinner.active = True
        self.status_label.text = f"'{keyword}' için PubMed taranıyor..."
        self.article_list.clear_widgets()

        threading.Thread(target=self._pubmed_worker, args=(keyword,), daemon=True).start()

    def _pubmed_worker(self, keyword):
        try:
            encoded = urllib.parse.quote(keyword)
            search_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={encoded}&retmode=json&retmax=6&sort=relevance"
            req = urllib.request.Request(search_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode('utf-8'))

            id_list = data.get('esearchresult', {}).get('idlist', [])
            if not id_list:
                Clock.schedule_once(lambda dt: self._display_results([], keyword))
                return

            ids_str = ",".join(id_list)
            summary_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={ids_str}&retmode=json"
            req2 = urllib.request.Request(summary_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req2, timeout=8) as resp2:
                sum_data = json.loads(resp2.read().decode('utf-8'))

            results = []
            res_dict = sum_data.get('result', {})
            for pmid in id_list:
                item = res_dict.get(pmid, {})
                title = item.get('title', 'Başlık bulunamadı')
                source = item.get('source', 'PubMed')
                pubdate = item.get('pubdate', '')
                authors = item.get('authors', [])
                first_author = authors[0]['name'] if authors else "Yazar belirtilmemiş"
                results.append({
                    'pmid': pmid,
                    'title': title,
                    'meta': f"{source} • {pubdate} • {first_author} et al.",
                    'url': f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                })

            Clock.schedule_once(lambda dt: self._display_results(results, keyword))

        except Exception:
            Clock.schedule_once(lambda dt: self._display_error(keyword))

    def _display_results(self, results, keyword):
        self.spinner.active = False
        if not results:
            self.status_label.text = "Canlı özet bulunamadı. Tarayıcıda aramayı deneyin."
            return

        self.status_label.text = f"PubMed üzerinden {len(results)} güncel makale bulundu:"
        for idx, art in enumerate(results):
            card = MDCard(
                orientation='vertical',
                padding=dp(12),
                spacing=dp(6),
                radius=[dp(12)],
                md_bg_color=(0.11, 0.16, 0.27, 0.92),
                size_hint_y=None,
                height=dp(115),
                opacity=0,
                ripple_behavior=True,
                on_press=lambda inst, u=art['url']: self.open_url(u)
            )
            title_lbl = MDLabel(
                text=art['title'],
                font_style="Subtitle2",
                bold=True,
                max_lines=3,
                shorten=True
            )
            meta_lbl = MDLabel(
                text=art['meta'],
                font_style="Caption",
                theme_text_color="Custom",
                text_color=(0.22, 0.74, 0.97, 1)
            )
            card.add_widget(title_lbl)
            card.add_widget(meta_lbl)
            self.article_list.add_widget(card)

            # Sıralı akıcı belirme animasyonu
            anim = Animation(opacity=1, duration=0.35 + (idx * 0.08), t='out_quad')
            anim.start(card)

    def _display_error(self, keyword):
        self.spinner.active = False
        self.status_label.text = "Bağlantı zaman aşımı. 'Tarayıcıda Aç' butonunu kullanın."
        toast("Canlı özet alınamadı, doğrudan tarayıcıda açabilirsiniz.")

    def open_url(self, url):
        webbrowser.open(url)

    def confirm_exit(self, instance):
        if not self.dialog:
            self.dialog = MDDialog(
                title="Uygulamadan Çık",
                text="MAKALE TARA PRO kapatılsın mı?",
                buttons=[
                    MDFlatButton(text="İPTAL", on_press=lambda x: self.dialog.dismiss()),
                    MDFillRoundFlatIconButton(
                        text="KAPAT",
                        icon="exit-to-app",
                        md_bg_color=(0.85, 0.25, 0.25, 1),
                        on_press=lambda x: App.get_running_app().stop()
                    ),
                ],
            )
        self.dialog.open()


if __name__ == '__main__':
    MAKALEARA().run()