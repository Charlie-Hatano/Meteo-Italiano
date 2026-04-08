import customtkinter as ctk
import requests
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import locale
import time # <--- Serve per il tempo tra i tasti

# Configurazione lingua per le date
try:
    locale.setlocale(locale.LC_TIME, "it_IT.UTF-8")
except:
    try: locale.setlocale(locale.LC_TIME, "it_IT")
    except: pass

class MeteoValidato(BaseModel):
    citta: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    temp_max: float; temp_min: float
    prob_pioggia: int = Field(ge=0, le=100)
    condizione: str

DESCRIZIONE_METEO = {
    0: "Soleggiato ☀️", 1: "Quasi Sereno 🌤️", 2: "Parz. Nuvoloso ⛅", 3: "Coperto ☁️",
    45: "Nebbia 🌫️", 48: "Nebbia Brinata 🌫️", 51: "Pioggerellina 🌦️", 
    61: "Pioggia Debole 🌦️", 63: "Pioggia Moderata 🌧️", 65: "Pioggia Forte 🌧️", 
    71: "Neve 🌨️", 80: "Rovesci 🌧️", 95: "Temporale ⛈️"
}

PROVINCE = sorted([
    "Agrigento", "Alessandria", "Ancona", "Aosta", "Arezzo", "Ascoli Piceno", 
    "Asti", "Avellino", "Bari", "Barletta-Andria-Trani", "Belluno", "Benevento", 
    "Bergamo", "Biella", "Bologna", "Bolzano", "Brescia", "Brindisi", "Cagliari", 
    "Caltanissetta", "Campobasso", "Caserta", "Catania", "Catanzaro", "Chieti", 
    "Como", "Cosenza", "Cremona", "Crotone", "Cuneo", "Enna", "Fermo", "Ferrara", 
    "Firenze", "Foggia", "Forlì-Cesena", "Frosinone", "Genova", "Gorizia", 
    "Grosseto", "Imperia", "Isernia", "L'Aquila", "La Spezia", "Latina", "Lecce", 
    "Lecco", "Livorno", "Lodi", "Lucca", "Macerata", "Mantova", "Massa-Carrara", 
    "Matera", "Messina", "Milano", "Modena", "Monza e della Brianza", "Napoli", 
    "Novara", "Nuoro", "Oristano", "Padova", "Palermo", "Parma", "Pavia", 
    "Perugia", "Pesaro e Urbino", "Pescara", "Piacenza", "Pisa", "Pistoia", 
    "Pordenone", "Potenza", "Prato", "Ragusa", "Ravenna", "Reggio Calabria", 
    "Reggio Emilia", "Rieti", "Rimini", "Roma", "Rovigo", "Salerno", "Sassari", 
    "Savona", "Siena", "Siracusa", "Sondrio", "Sud Sardegna", "Taranto", "Teramo", 
    "Terni", "Torino", "Trapani", "Trento", "Treviso", "Trieste", "Udine", 
    "Varese", "Venezia", "Verbano-Cusio-Ossola", "Vercelli", "Verona", 
    "Vibo Valentia", "Vicenza", "Viterbo"
])

class MeteoItaliano(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Meteo Italiano")
        self.geometry("400x600")

        # Variabili per il fix della digitazione
        self.buffer_ricerca = ""
        self.ultimo_tasto_time = 0

        self.oggi = datetime.now()
        self.mappa_date = {} 
        valori_menu = []
        for i in range(1, 8):
            data_f = self.oggi + timedelta(days=i)
            testo_menu = data_f.strftime("%d %B") 
            valori_menu.append(testo_menu)
            self.mappa_date[testo_menu] = data_f.strftime("%Y-%m-%d")

        ctk.CTkLabel(self, text="Seleziona Provincia:", font=("Arial", 13, "bold")).pack(pady=(20, 5))
        self.combo_provincia = ctk.CTkComboBox(self, values=PROVINCE, width=250, state="readonly")
        self.combo_provincia.pack(pady=5)
        self.combo_provincia.set("Roma")
        
        # --- FIX EVENTI ---
        # Usiamo bind_all così la rotella e la tastiera funzionano anche a menu APERTO
        self.bind_all("<MouseWheel>", self.scorrimento_rotella)
        self.bind_all("<Key>", self.salto_lettera)
        

        self.combo_provincia.bind("<MouseWheel>", self.scorrimento_rotella)

        def _focus_combo(event):
            self.combo_provincia.focus_set()
        self.combo_provincia.bind("<Button-1>", _focus_combo)

   
        # FIX: Abilita anche le FRECCE SU/GIÙ per scorrere la combo provincia (oltre alla rotellina)
        # Con questo fix puoi usare ↑ (freccia su) e ↓ (freccia giù) per cambiare la provincia, anche quando la combo è APERTA o CHIUSA.
        
        def _combo_arrow_keys(event):
            valori = self.combo_provincia.cget("values")
            corrente = self.combo_provincia.get()
            try:
                indice = valori.index(corrente)
                if event.keysym == "Up":
                    nuovo_indice = max(0, indice - 1)
                elif event.keysym == "Down":
                    nuovo_indice = min(len(valori) - 1, indice + 1)
                else:
                    return
                self.combo_provincia.set(valori[nuovo_indice])
            except Exception:
                pass

        self.combo_provincia.bind("<Up>", _combo_arrow_keys)
        self.combo_provincia.bind("<Down>", _combo_arrow_keys)




        ctk.CTkLabel(self, text="Seleziona Giorno:", font=("Arial", 13, "bold")).pack(pady=(15, 5))
        self.combo_giorno = ctk.CTkComboBox(self, values=valori_menu, width=250, state="readonly")
        self.combo_giorno.pack(pady=5)
        self.combo_giorno.set(valori_menu[0])

        self.btn_genera = ctk.CTkButton(self, text="Genera Bollettino", command=self.genera_bollettino, height=45, font=("Arial", 12, "bold"))
        self.btn_genera.pack(pady=25)

        self.btn_pulisci = ctk.CTkButton(self, text="Nuova Ricerca", command=self.pulisci, fg_color="#555555", width=120)
        self.btn_pulisci.pack(pady=0)

        self.label_risultato = ctk.CTkLabel(self, text="", font=("Courier New", 13), justify="left", wraplength=350)
        self.label_risultato.pack(pady=30)

    def scorrimento_rotella(self, event):
        # Facciamo scorrere la combo solo se il mouse è sopra di essa
        contesto = self.winfo_containing(event.x_root, event.y_root)
        if contesto == self.combo_provincia or "entry" in str(contesto):
            valori = self.combo_provincia.cget("values")
            corrente = self.combo_provincia.get()
            try:
                indice = valori.index(corrente)
                # event.delta > 0 è scroll su, < 0 è scroll giù
                nuovo_indice = max(0, indice - 1) if event.delta > 0 else min(len(valori) - 1, indice + 1)
                self.combo_provincia.set(valori[nuovo_indice])
            except: pass

    def salto_lettera(self, event):
        tasto = event.char.lower()
        if not tasto or not tasto.isalnum(): return
        
        # Logica buffer: se premi M e I entro 0.7 secondi, cerca "mi"
        ora = time.time()
        if ora - self.ultimo_tasto_time < 0.7:
            self.buffer_ricerca += tasto
        else:
            self.buffer_ricerca = tasto
        self.ultimo_tasto_time = ora

        valori = self.combo_provincia.cget("values")
        for v in valori:
            if v.lower().startswith(self.buffer_ricerca):
                self.combo_provincia.set(v)
                break

    def genera_bollettino(self):
        nome_citta = self.combo_provincia.get()
        data_testo = self.combo_giorno.get()
        data_iso = self.mappa_date[data_testo]
        self.label_risultato.configure(text="Recupero dati meteo...")
        self.update()
        try:
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={nome_citta}&count=1&language=it&format=json"
            geo_res = requests.get(geo_url, timeout=5).json()
            res = geo_res["results"][0]
            lat, lon = res["latitude"], res["longitude"]

            meteo_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weathercode&timezone=Europe%2FRome&start_date={data_iso}&end_date={data_iso}"
            m_res = requests.get(meteo_url, timeout=5).json()
            d = m_res["daily"]
            desc = DESCRIZIONE_METEO.get(d["weathercode"][0], "☁️ Nubi sparse")

            dati = MeteoValidato(
                citta=nome_citta, lat=lat, lon=lon,
                temp_max=d["temperature_2m_max"][0], 
                temp_min=d["temperature_2m_min"][0],
                prob_pioggia=d["precipitation_probability_max"][0], condizione=desc
            )

            self.label_risultato.configure(text=(
                f"╔═══════════════════════════════╗\n"
                f"    BOLLETTINO DEL {data_testo.upper()}\n"
                f"╚═══════════════════════════════╝\n\n"
                f" LOCALITÀ:  {dati.citta.upper()}\n"
                f" COORD:     {dati.lat}, {dati.lon}\n"
                f" METEO:     {dati.condizione.upper()}\n"
                f" PIOGGIA:   {dati.prob_pioggia}%\n"
                f" TEMP MIN:  {dati.temp_min}°C\n"
                f" TEMP MAX:  {dati.temp_max}°C\n"
                f"---------------------------------\n"
                f" STATO:     ✅ DATI VALIDATI\n\n"
                f" Dati forniti da Open-Meteo.com"
            ))
        except:
            self.label_risultato.configure(text="Errore nel recupero dati.")

    def pulisci(self):
        self.label_risultato.configure(text="")

if __name__ == "__main__":
    app = MeteoItaliano()
    app.mainloop()