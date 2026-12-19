import json
import os  # Used to delete temporary image files after prediction
import asyncio  # Used to run the model in a background thread without blocking the bot
import random
import discord
from discord.ext import commands
from model import predict_waste  # Imports waste prediction, bin destination, and random fact logic

SCORES_FILE = "scores.json"
LANG_FILE = "lang.json"
DEFAULT_LANG = "en"

# NOT 2: mesajları okuyabilmesi için ve '!' ile başlatılabilmesi için kod yaz (Bitti)

intents = discord.Intents.default()
intents.message_content = True
# Disables default help so the custom !help command works without conflict
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)


MESSAGES = {
    "en": {
        "already_playing": "You already have an active round in progress!",
        "lang_updated": "Language set to **English**.",
        "lang_usage": "Please choose a supported language: `!lang en` or `!lang tr`.",
        "time_up": "Time is up! The answer was {correct}.",
        "invalid_option": "Invalid option! Please type A, B, C, or D. The answer was {correct}.",
        "correct": "Correct! Level up! Current level: {level} | Score: {score}",
        "wrong": "Not quite the answer! The answer was {correct}. Current level: {level} | Score: {score}",
        "new_best": "Round finished! Final score: {score} | Reached Level: {level}. New personal best!",
        "finished": "Round finished! Final score: {score} | Reached Level: {level}. Personal best: {best}",
        "no_best": "You have not played yet. Because of that, your score is 0. Type !question to start learning while playing!",
        "your_best": "Your personal best score is: {best}",
    },
    "tr": {
        "already_playing": "Zaten devam eden bir turun var!",
        "lang_updated": "Dil **Türkçe** olarak ayarlandı.",
        "lang_usage": "Lütfen desteklenen bir dil seç: `!lang tr` veya `!lang en`.",
        "time_up": "Süre doldu! Doğru cevap: {correct}.",
        "invalid_option": "Geçersiz şık! Lütfen A, B, C veya D yaz. Doğru cevap: {correct}.",
        "correct": "Doğru! Seviye atladın! Mevcut seviye: {level} | Puan: {score}",
        "wrong": "Tam olarak değil! Doğru cevap: {correct}. Mevcut seviye: {level} | Puan: {score}",
        "new_best": "Tur bitti! Son puan: {score} | Ulaşılan Seviye: {level}. Yeni kişisel rekor!",
        "finished": "Tur bitti! Son puan: {score} | Ulaşılan Seviye: {level}. Kişisel rekor: {best}",
        "no_best": "Henüz hiç oynamadın. Bu yüzden puanın 0. Öğrenirken oynamak için !question yaz!",
        "your_best": "Kişisel en yüksek puanın: {best}",
    },
}


QUESTIONS = [

    {
        "question": "Which gas traps heat in the atmosphere on Earth?",
        "options": ["A) Noble Gases", "B) GreenHouse gases", "C) Inert gases", "D) Halogens" ],
        "answer": "B",
        "information": "Carbon dioxide (CO₂), methane (CH₄), and nitrous oxide are the primary greenhouse gases which trap heat on Earth.",
        "tr": {
            "question": "Dünya atmosferinde ısıyı tutan gazlar hangileridir?",
            "options": ["A) Soy gazlar", "B) Sera gazları", "C) Asal gazlar", "D) Halojenler"],
            "information": "Karbondioksit (CO₂), metan (CH₄) ve diazot monoksit Dünya'da ısıyı tutan başlıca sera gazlarıdır.",
        },
    },

    {
        "question": "What happens to ocean water as it absorbs excess carbon dioxide (CO₂) from the atmosphere?",
        "options": ["A) It becomes more alkaline", "B) It undergoes ocean acidification", "C) Its salinity drops to zero", "D) It stops circulating completely"],
        "answer": "B",
        "information": "CO₂ reacts with seawater to form carbonic acid, lowering the ocean's pH and harming coral reefs and shellfish.",
        "tr": {
            "question": "Okyanus suyu atmosferdeki fazla karbondioksiti (CO₂) emdikçe ne olur?",
            "options": ["A) Daha alkali hale gelir", "B) Okyanus asitlenmesine uğrar", "C) Tuzluluğu sıfıra düşer", "D) Dolaşımı tamamen durur"],
            "information": "CO₂ deniz suyuyla tepkimeye girerek karbonik asit oluşturur; bu da okyanusun pH değerini düşürerek mercan resiflerine ve kabuklu deniz canlılarına zarar verir.",
        },
    },

    {
        "question": "How does large-scale deforestation accelerate climate change?",
        "options": ["A) Trees release nitrogen gas when cut", "B) Fewer trees are available to absorb CO₂ and stored carbon is released", "C) Forests block sunlight from warming the ground", "D) Cutting trees increases cloud formation"],
        "answer": "B",
        "information": "Forests act as major carbon sinks; clearing or burning them releases stored carbon back into the atmosphere. That's why trees are important for our Earth's life.",
        "tr": {
            "question": "Büyük ölçekli ormansızlaşma iklim değişikliğini nasıl hızlandırır?",
            "options": ["A) Ağaçlar kesilince azot gazı salar", "B) CO₂ emecek daha az ağaç kalır ve depolanan karbon açığa çıkar", "C) Ormanlar güneş ışığının yeri ısıtmasını engeller", "D) Ağaç kesmek bulut oluşumunu artırır"],
            "information": "Ormanlar önemli karbon yutaklarıdır; kesilmeleri veya yakılmaları depolanan karbonu atmosfere geri verir. Ağaçların Dünya'daki yaşam için önemi buradan gelir.",
        },
    },

    {
        "question": "What is the albedo effect in the context of melting Arctic sea ice?",
        "options": ["A) Dark ocean water absorbs more solar heat than bright white ice", "B) Melting ice cools the surrounding ocean currents", "C) Ice reflects less sunlight as it thickens", "D) Clouds trap cold air over the poles"],
        "answer": "A",
        "information": "White ice reflects most sunlight, whereas darker exposed ocean water absorbs heat, creating a warming feedback loop.",
        "tr": {
            "question": "Kutup deniz buzlarının erimesi bağlamında albedo etkisi nedir?",
            "options": ["A) Koyu renkli okyanus suyu, parlak beyaz buza göre daha fazla güneş ısısı emer", "B) Eriyen buz çevredeki okyanus akıntılarını soğutur", "C) Buz kalınlaştıkça güneş ışığını daha az yansıtır", "D) Bulutlar kutuplarda soğuk havayı hapseder"],
            "information": "Beyaz buz güneş ışığının çoğunu yansıtırken, açığa çıkan koyu renkli okyanus suyu ısıyı emer ve ısınmayı artıran bir geri besleme döngüsü oluşturur.",
        },
    },

    {
        "question": "Which greenhouse gas is released in large amounts from livestock farming, rice paddies, and landfills?",
        "options": ["A) Ozone (O₃)", "B) Methane (CH₄)", "C) Argon (Ar)", "D) Sulfur dioxide (SO₂)"],
        "answer": "B",
        "information": "Methane traps far more heat per molecule than CO₂ over a 20-year period, making it a potent short-lived climate pollutant.",
        "tr": {
            "question": "Hayvancılık, çeltik tarlaları ve çöp depolama alanlarından yüksek miktarda salınan sera gazı hangisidir?",
            "options": ["A) Ozon (O₃)", "B) Metan (CH₄)", "C) Argon (Ar)", "D) Kükürt dioksit (SO₂)"],
            "information": "Metan, 20 yıllık dönemde molekül başına CO₂'den çok daha fazla ısı tutar; bu da onu güçlü ve kısa ömürlü bir iklim kirleticisi yapar.",
        },
    },

    {
        "question": "What is 'permafrost', and why does its thawing concern climate scientists?",
        "options": ["A) Deep ocean ice that raises tides when melted", "B) Permanently frozen ground that releases trapped methane and CO₂ as it thaws", "C) High-altitude snow that reflects UV rays", "D) Glacial freshwater lakes in mountain ranges"],
        "answer": "B",
        "information": "Arctic permafrost holds vast amounts of ancient organic carbon that decomposes into greenhouse gases when thawed.",
        "tr": {
            "question": "'Permafrost' nedir ve çözülmesi neden iklim bilimcileri endişelendirir?",
            "options": ["A) Eridiğinde gelgitleri yükselten derin okyanus buzu", "B) Çözüldükçe içeride hapsolmuş metan ve CO₂ salan sürekli donmuş toprak", "C) UV ışınlarını yansıtan yüksek irtifa karı", "D) Sıradağlardaki buzul tatlı su gölleri"],
            "information": "Kutup permafrostu büyük miktarda eski organik karbon barındırır; çözündüğünde bu karbon ayrışarak sera gazlarına dönüşür.",
        },
    },

    {
        "question": "Which of the following best defines a 'carbon sink'?",
        "options": ["A) A factory that produces fossil fuels", "B) A natural or artificial reservoir that absorbs more carbon than it releases", "C) A tax placed on industrial emissions", "D) A device that measures air pollution"],
        "answer": "B",
        "information": "Oceans, forests, and healthy soils are major natural carbon sinks that help regulate atmospheric CO₂ levels.",
        "tr": {
            "question": "Aşağıdakilerden hangisi 'karbon yutağını' en iyi tanımlar?",
            "options": ["A) Fosil yakıt üreten fabrika", "B) Saldığından daha fazla karbonu emen doğal veya yapay hazne", "C) Endüstriyel emisyonlara uygulanan vergi", "D) Hava kirliliğini ölçen cihaz"],
            "information": "Okyanuslar, ormanlar ve sağlıklı topraklar atmosferdeki CO₂ seviyesinin dengelenmesine yardımcı olan başlıca doğal karbon yutaklarıdır.",
        },
    },

    {
        "question": "Why are coral reefs experiencing widespread 'bleaching' events?",
        "options": ["A) Overfishing removes all algae", "B) Warmer ocean temperatures cause corals to expel their symbiotic algae", "C) Increased moonlight penetrates deeper water", "D) Ocean currents carry excess sand onto reefs"],
        "answer": "B",
        "information": "When water stays too warm, corals expel the colorful algae living in their tissues, turning white and becoming vulnerable to starvation.",
        "tr": {
            "question": "Mercan resiflerinde yaygın 'ağarma' olayları neden yaşanıyor?",
            "options": ["A) Aşırı avlanma tüm algleri yok eder", "B) Isınan okyanus sıcaklıkları mercanların ortak yaşadığı algleri dışarı atmasına yol açar", "C) Artan ay ışığı daha derin sulara ulaşır", "D) Okyanus akıntıları resiflerin üzerine fazla kum taşır"],
            "information": "Su uzun süre fazla sıcak kaldığında mercanlar dokularında yaşayan renkli algleri dışarı atar; bu durum beyazlamalarına ve besinsiz kalmaya karşı savunmasızlaşmalarına neden olur.",
        },
    },

    {
        "question": "What is the main difference between climate 'mitigation' and climate 'adaptation'?",
        "options": ["A) Mitigation reduces emissions; adaptation adjusts to the impacts of climate change", "B) Mitigation is for cities; adaptation is only for oceans", "C) Mitigation focuses on weather forecasts; adaptation stops volcanic eruptions", "D) There is no difference between the two terms"],
        "answer": "A",
        "information": "Switching to solar power is mitigation, while building seawalls or planting drought-resistant crops is adaptation.",
        "tr": {
            "question": "İklim 'azaltımı' ile iklim 'uyumu' arasındaki temel fark nedir?",
            "options": ["A) Azaltım emisyonları düşürür; uyum iklim değişikliğinin etkilerine göre düzenleme yapar", "B) Azaltım şehirler içindir; uyum yalnızca okyanuslar içindir", "C) Azaltım hava tahminine odaklanır; uyum volkanik patlamaları durdurur", "D) İki terim arasında fark yoktur"],
            "information": "Güneş enerjisine geçmek azaltımdır; deniz duvarı örmek veya kuraklığa dayanıklı ürünler ekmek ise uyumdur.",
        },
    },

    {
        "question": "Which sector is the single largest contributor to global greenhouse gas emissions?",
        "options": ["A) Waste management", "B) Energy production (electricity and heat)", "C) Aviation alone", "D) Textile manufacturing"],
        "answer": "B",
        "information": "Burning coal, oil, and natural gas to generate electricity and heat accounts for the largest share of global emissions.",
        "tr": {
            "question": "Küresel sera gazı emisyonlarına tek başına en büyük katkıyı hangi sektör yapar?",
            "options": ["A) Atık yönetimi", "B) Enerji üretimi (elektrik ve ısı)", "C) Yalnızca havacılık", "D) Tekstil üretimi"],
            "information": "Elektrik ve ısı üretmek için kömür, petrol ve doğal gaz yakılması küresel emisyonların en büyük payını oluşturur.",
        },
    },

    {
        "question": "How do electric vehicles (EVs) help reduce climate change compared to gasoline cars?",
        "options": ["A) They produce zero tailpipe exhaust emissions", "B) They cool the air around the road", "C) They never need electricity", "D) They remove CO2 from clouds while driving"],
        "answer": "A",
        "information": "Electric vehicles have no tailpipe emissions, and when charged with clean energy like wind or solar, their overall climate impact is much lower.",
        "tr": {
            "question": "Elektrikli araçlar (EV), benzinli otomobillere kıyasla iklim değişikliğini azaltmaya nasıl yardımcı olur?",
            "options": ["A) Egzoz emisyonu üretmezler", "B) Yol çevresindeki havayı soğuturlar", "C) Hiç elektriğe ihtiyaç duymazlar", "D) Sürüş sırasında bulutlardaki CO2'yi temizlerler"],
            "information": "Elektrikli araçların egzoz emisyonu yoktur ve rüzgâr ya da güneş gibi temiz enerjiyle şarj edildiklerinde toplam iklim etkileri çok daha düşüktür.",
        },
    },

    {
        "question": "What does 'renewable energy' mean?",
        "options": ["A) Energy from sources that naturally replenish quickly", "B) Energy that only comes from coal mines", "C) Energy that cannot be stored or moved", "D) Energy created by burning plastic"],
        "answer": "A",
        "information": "Solar, wind, hydro, and geothermal energy renew naturally and produce far fewer greenhouse gases than fossil fuels.",
        "tr": {
            "question": "'Yenilenebilir enerji' ne anlama gelir?",
            "options": ["A) Doğal olarak hızla kendini yenileyen kaynaklardan elde edilen enerji", "B) Yalnızca kömür madenlerinden gelen enerji", "C) Depolanamayan veya taşınamayan enerji", "D) Plastik yakılarak üretilen enerji"],
            "information": "Güneş, rüzgâr, hidroelektrik ve jeotermal enerji doğal olarak yenilenir ve fosil yakıtlara göre çok daha az sera gazı üretir.",
        },
    },

    {
        "question": "Why are wildfires becoming more frequent or intense in many dry regions?",
        "options": ["A) Higher temperatures and longer droughts dry out plants and soil", "B) Rain makes dry wood burn faster", "C) Wind stops blowing during hot weather", "D) Cold ocean water heats up forests"],
        "answer": "A",
        "information": "Warmer temperatures dry out vegetation more quickly, turning forests and grasslands into easier fuel when a spark starts.",
        "tr": {
            "question": "Birçok kurak bölgede orman yangınları neden daha sık veya daha şiddetli hale geliyor?",
            "options": ["A) Daha yüksek sıcaklıklar ve uzun kuraklıklar bitkileri ve toprağı kurutur", "B) Yağmur kuru odunun daha hızlı yanmasını sağlar", "C) Sıcak havalarda rüzgâr esmeyi durdurur", "D) Soğuk okyanus suyu ormanları ısıtır"],
            "information": "Daha sıcak hava bitki örtüsünü daha hızlı kurutur; bir kıvılcım çıktığında ormanlar ve meralar çok daha kolay tutuşan yakıta dönüşür.",
        },
    },

    {
        "question": "What is a 'fossil fuel'?",
        "options": ["A) A fuel formed over millions of years from ancient organic matter", "B) A battery made from plant leaves", "C) Fuel produced only by wind turbines", "D) Water vapor trapped in clouds"],
        "answer": "A",
        "information": "Coal, oil, and natural gas formed from ancient organisms and release stored carbon into the atmosphere when burned.",
        "tr": {
            "question": "'Fosil yakıt' nedir?",
            "options": ["A) Milyonlarca yıl içinde eski organik maddelerden oluşan yakıt", "B) Bitki yapraklarından yapılan batarya", "C) Yalnızca rüzgâr türbinlerinin ürettiği yakıt", "D) Bulutlarda hapsolmuş su buharı"],
            "information": "Kömür, petrol ve doğal gaz eski canlı kalıntılarından oluşur ve yakıldıklarında depolanan karbonu atmosfere salar.",
        },
    },

    {
        "question": "How does melting land ice (such as glaciers and ice sheets) affect coastlines?",
        "options": ["A) It adds water to the ocean and raises sea levels", "B) It lowers sea levels everywhere", "C) It turns ocean water into fresh lakes", "D) It stops tides from happening"],
        "answer": "A",
        "information": "Water that was stored on land in glaciers and ice sheets flows into the oceans, contributing to sea-level rise.",
        "tr": {
            "question": "Kara üzerindeki buzulların ve buz tabakalarının erimesi kıyı şeritlerini nasıl etkiler?",
            "options": ["A) Okyanusa su ekleyerek deniz seviyesini yükseltir", "B) Her yerde deniz seviyesini düşürür", "C) Okyanus suyunu tatlı su göllerine dönüştürür", "D) Gelgitlerin oluşmasını engeller"],
            "information": "Buzullarda ve buz tabakalarında karada depolanan su okyanuslara karışarak deniz seviyesinin yükselmesine katkıda bulunur.",
        },
    },

    {
        "question": "Which daily habit can help lower a person's food-related carbon footprint?",
        "options": ["A) Reducing food waste and eating more plant-based meals", "B) Throwing away extra food every day", "C) Buying out-of-season foods flown long distances only", "D) Boiling extra water and pouring it out"],
        "answer": "A",
        "information": "Wasted food wastes the energy, water, and land used to grow it, and decomposing food in landfills releases methane.",
        "tr": {
            "question": "Hangi günlük alışkanlık bir kişinin gıda kaynaklı karbon ayak izini azaltmaya yardımcı olabilir?",
            "options": ["A) Gıda israfını azaltmak ve daha fazla bitki temelli öğün tüketmek", "B) Her gün fazla yiyeceği çöpe atmak", "C) Yalnızca uzak mesafelerden uçakla getirilen mevsim dışı gıdalar almak", "D) Fazladan su kaynatıp dökmek"],
            "information": "İsraf edilen gıda, üretimi için harcanan enerjiyi, suyu ve toprağı boşa çıkarır; çöp sahalarında çürüyen gıdalar ise metan salar.",
        },
    },

    {
        "question": "What is the 'greenhouse effect' in simple terms?",
        "options": ["A) Certain gases trap some of the heat radiating from Earth's surface", "B) Glass roofs are built over farmland", "C) Sunlight is blocked from reaching Earth", "D) Oxygen turns into carbon dioxide at night"],
        "answer": "A",
        "information": "A natural greenhouse effect keeps Earth warm enough for life, but extra greenhouse gases trap too much heat and warm the planet.",
        "tr": {
            "question": "Basitçe 'sera etkisi' nedir?",
            "options": ["A) Bazı gazların Dünya yüzeyinden yayılan ısının bir kısmını tutması", "B) Tarım arazilerinin üzerine cam çatılar yapılması", "C) Güneş ışığının Dünya'ya ulaşmasının engellenmesi", "D) Oksijenin geceleri karbondioksite dönüşmesi"],
            "information": "Doğal sera etkisi Dünya'yı yaşam için yeterince sıcak tutar; ancak fazla sera gazları gereğinden fazla ısı tutarak gezegeni ısıtır.",
        },
    },

    {
        "question": "Why do extreme heatwaves pose a serious risk to people and cities?",
        "options": ["A) High heat can cause heat illness and strain power grids", "B) Extreme heat makes all buildings shrink", "C) Heatwaves freeze water pipes in summer", "D) Cities cannot use fans or shade during heat"],
        "answer": "A",
        "information": "Long heatwaves can lead to heat exhaustion or heat stroke, especially for vulnerable groups, while heavy air conditioning strains electricity grids.",
        "tr": {
            "question": "Aşırı sıcak dalgaları insanlar ve şehirler için neden ciddi bir risk oluşturur?",
            "options": ["A) Yüksek sıcaklık ısıya bağlı hastalıklara yol açabilir ve elektrik şebekelerini zorlayabilir", "B) Aşırı sıcak tüm binaların küçülmesine neden olur", "C) Sıcak dalgaları yazın su borularını dondurur", "D) Şehirler sıcak havalarda vantilatör veya gölge kullanamaz"],
            "information": "Uzun süren sıcak dalgaları özellikle hassas gruplarda ısı bitkinliğine veya sıcak çarpmasına yol açarken, yoğun klima kullanımı elektrik şebekelerini zorlar.",
        },
    },

    {
        "question": "How do wetlands and coastal mangroves help with climate change?",
        "options": ["A) They store carbon and buffer coasts against storms and waves", "B) They turn salt water into oil", "C) They block all wind across continents", "D) They stop plants from growing nearby"],
        "answer": "A",
        "information": "Mangroves, marshes, and wetlands trap large amounts of carbon in their soil and protect shorelines from erosion and storm surges.",
        "tr": {
            "question": "Sulak alanlar ve kıyı mangrovları iklim değişikliğine karşı nasıl katkı sağlar?",
            "options": ["A) Karbon depolar ve kıyıları fırtınalar ile dalgalara karşı korur", "B) Tuzlu suyu petrole dönüştürürler", "C) Kıtalar genelindeki tüm rüzgârları keserler", "D) Yakınlarda bitkilerin büyümesini engellerler"],
            "information": "Mangrovlar, bataklıklar ve sulak alanlar topraklarında büyük miktarda karbon tutar ve kıyıları erozyon ile fırtına kabarmalarına karşı korur.",
        },
    },

    {
        "question": "What does 'net zero' emissions generally mean?",
        "options": ["A) Cutting emissions as much as possible and balancing any remaining ones", "B) Stopping all human breathing", "C) Never using electricity again", "D) Deleting all weather data"],
        "answer": "A",
        "information": "Net zero means sharply reducing greenhouse gas emissions and offsetting remaining emissions through removals like forest restoration.",
        "tr": {
            "question": "'Net sıfır' emisyon genel olarak ne anlama gelir?",
            "options": ["A) Emisyonları olabildiğince azaltmak ve kalanları dengelemek", "B) Tüm insanların nefes almasını durdurmak", "C) Bir daha hiç elektrik kullanmamak", "D) Tüm hava durumu verilerini silmek"],
            "information": "Net sıfır, sera gazı emisyonlarını keskin biçimde azaltmak ve kalan emisyonları orman restorasyonu gibi yöntemlerle atmosferden uzaklaştırarak dengelemektir.",
        },
    }

]


def load_scores(filepath=SCORES_FILE):
    # JSON anahtarları metin olduğu için kullanıcı ID'lerini int'e çevirerek sözlük anahtarlarını tutarlı tutuyoruz
    if not os.path.exists(filepath):
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            raw_data = json.load(file)
        return {int(user_id): int(score) for user_id, score in raw_data.items()}
    except (OSError, ValueError, TypeError):
        # Bozuk veya okunamayan rekor dosyası yüzünden botun açılışta çökmesini önler
        return {}


def save_scores(scores_dict, filepath=SCORES_FILE):
    try:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump({str(k): v for k, v in scores_dict.items()}, file, indent=2)
    except OSError:
        # Disk veya izin hatası oluşsa bile oyun akışının yarıda kesilmemesi için hatayı yutuyoruz
        pass


def load_languages(filepath=LANG_FILE):
    # Bot yeniden başladığında kullanıcıların seçtiği dilin korunması için dili dosyadan okuyoruz
    if not os.path.exists(filepath):
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            raw_data = json.load(file)
        return {
            int(uid): (val if val in MESSAGES else DEFAULT_LANG)
            for uid, val in raw_data.items()
        }
    except (OSError, ValueError, TypeError):
        # Bozuk dil dosyası yüzünden botun açılışta çökmesini engeller
        return {}


def save_languages(lang_dict, filepath=LANG_FILE):
    try:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump({str(k): v for k, v in lang_dict.items()}, file, indent=2)
    except OSError:
        # Disk veya izin hatası oluşsa bile komut akışını kesmemek için hatayı yutuyoruz
        pass


def get_lang(user_id: int) -> str:
    return user_languages.get(user_id, DEFAULT_LANG)


def tr_msg(user_id: int, key: str, **kwargs) -> str:
    # Eksik çeviri anahtarı olsa bile mesajın boş kalmaması için varsayılan dile geri düşüyoruz
    lang = get_lang(user_id)
    template = MESSAGES.get(lang, MESSAGES[DEFAULT_LANG]).get(
        key, MESSAGES[DEFAULT_LANG][key]
    )
    return template.format(**kwargs)


def get_question_view(question_item: dict, lang: str) -> dict:
    # İngilizce soruları bozmadan, seçili dil Türkçe ise ve çeviri mevcutsa tr alanını seçer
    if lang == "tr" and "tr" in question_item:
        return question_item["tr"]
    return question_item


def get_correct_option_text(question_item, options_list=None):
    # Yanlış cevapta veya süre dolduğunda yalnızca harf değil şıkkın tamamını göstermek için eşleşen metni bulur
    correct_letter = question_item["answer"]
    options = options_list if options_list is not None else question_item["options"]
    for option in options:
        if option.strip().upper().startswith(f"{correct_letter})"):
            return option
    return correct_letter


best_scores = load_scores()  # Stores each user's highest score keyed by user_id so scores are not lost
user_languages = load_languages()  # Stores each user's selected language keyed by user_id
active_players = set()  # Stores user_ids of players who currently have an active round in progress


@bot.command(name="lang")
async def set_language(ctx, choice: str = None):
    user_id = ctx.author.id
    if not choice:
        await ctx.send(tr_msg(user_id, "lang_usage"))
        return

    normalized = choice.strip().lower()
    if normalized not in ("en", "tr"):
        await ctx.send(tr_msg(user_id, "lang_usage"))
        return

    user_languages[user_id] = normalized
    save_languages(user_languages)  # Dil seçimini bot yeniden başlasa da saklamak için dosyaya yazıyoruz
    await ctx.send(tr_msg(user_id, "lang_updated"))


@bot.command()
async def question(ctx):
    user_id = ctx.author.id  # Gets the unique Discord ID of the player who ran the command

    if user_id in active_players:  # Prevents a user from starting a second round at once so questions and rounds do not mix up
        await ctx.send(tr_msg(user_id, "already_playing"))
        return  # Sends the warning message and exits the function early so a duplicate round does not start

    active_players.add(user_id)  # Marks the player as currently playing so they cannot start another round

    try:  # Ensures cleanup runs at the end even if an unexpected error occurs
        score = 0  # Starts the current round score at zero
        level = 1  # Starts the player at Level 1
        valid_options = ["A", "B", "C", "D"]  # List of all accepted valid option letters
        selected_questions = random.sample(QUESTIONS, 5)  # Picks 5 unique random questions to prevent repeats
        lang = get_lang(user_id)

        for question_no, selected_question in enumerate(selected_questions, start=1):  # Numbers the 5 selected questions from 1 to 5
            time_limit = max(10, 35 - (level * 5))  # Decreases time by 5s as level rises, capped at 10 seconds
            q_view = get_question_view(selected_question, lang)
            options_text = "\n".join(q_view["options"])
            correct_option_text = get_correct_option_text(selected_question, q_view["options"])

            # Sohbeti bölmemek ve şıkların sırasının ayrı mesajlarda karışmaması için soru ile şıkları tek mesajda gönderiyoruz
            header = (
                f"Seviye {level} ({time_limit}sn) | Soru {question_no}/5: {q_view['question']}"
                if lang == "tr"
                else f"Level {level} ({time_limit}s) | Question {question_no}/5: {q_view['question']}"
            )
            await ctx.send(f"{header}\n{options_text}")

            def check(msg):  # Verifies that the reply comes from the same user in the same channel
                return msg.author == ctx.author and msg.channel == ctx.channel

            try:  # Waits for the player's answer within the allowed time limit
                reply = await bot.wait_for("message", timeout=time_limit, check=check)
            except TimeoutError:  # Runs when time runs out
                await ctx.send(tr_msg(user_id, "time_up", correct=correct_option_text))
                await ctx.send(q_view["information"])  # Shares the educational note after time runs out
                continue  # Moves directly to the next question

            user_answer = reply.content.strip().upper()  # Removes leading/trailing spaces and converts lowercase to uppercase, preventing false wrong answers from typing differences

            if user_answer not in valid_options:  # Checks whether the input is A, B, C, or D; warns and shows the right answer if invalid
                await ctx.send(tr_msg(user_id, "invalid_option", correct=correct_option_text))
                await ctx.send(q_view["information"])  # Still shows the climate info even if invalid, since the info matters
                continue  # Moves to the next question without awarding points

            if user_answer == selected_question["answer"]:  # Checks if the chosen letter matches the correct answer; if so:
                score += 10  # Adds 10 points for a correct answer
                level += 1  # Increases the level by 1 for the next question
                await ctx.send(tr_msg(user_id, "correct", level=level, score=score))  # Shows the current level and score
            else:  # Runs when the choice is between A and D but is incorrect
                await ctx.send(tr_msg(user_id, "wrong", correct=correct_option_text, level=level, score=score))

            await ctx.send(q_view["information"])  # Sends the explanation text for the answered question

        old_best = best_scores.get(user_id, 0)  # Gets the player's previous best score, or 0 if they have none

        if score > old_best:  # Checks if this round's score beats the previous record
            best_scores[user_id] = score  # Saves the new personal best score if it beat the old record
            save_scores(best_scores)  # Bot yeniden başladığında rekorlar kaybolmasın diye dosyaya yazıyoruz
            await ctx.send(tr_msg(user_id, "new_best", score=score, level=level))
        else:  # Keeps the old record when the new score is equal or lower
            # İlk turda 0 puan alındığında da kayıtlı olmayan kullanıcıda KeyError oluşmaması için .get kullanıyoruz
            await ctx.send(tr_msg(user_id, "finished", score=score, level=level, best=best_scores.get(user_id, old_best)))
    finally:  # Always runs whether the round finishes normally or exits with an error
        active_players.discard(user_id)  # Removes the player from the set so they can start another round, preventing lockups


@bot.command()
async def best(ctx):
    user_id = ctx.author.id  # Gets the ID of the user checking their personal best

    if user_id in best_scores:  # Checks if the user has a saved record
        user_best = best_scores[user_id]
        await ctx.send(tr_msg(user_id, "your_best", best=user_best))
    else:  # Runs for users who have not completed a round yet
        await ctx.send(tr_msg(user_id, "no_best"))


@bot.command(name="scan")  # Scans an attached waste image and returns class, bin, and a random fact
async def scan(ctx):
    if not ctx.message.attachments:  # Stops if the user ran !scan without attaching a file
        await ctx.send("Please attach a waste photo with `!scan` (e.g., type `!scan` and upload an image).")
        return

    attachment = ctx.message.attachments[0]  # Takes the first uploaded attachment
    if not attachment.filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):  # Checks allowed image extensions
        await ctx.send("Please send a valid image file (`.png`, `.jpg`, `.jpeg`, or `.webp`).")
        return

    temp_path = f"temp_{ctx.author.id}_{attachment.filename}"  # Unique temporary file path per user
    await attachment.save(temp_path)  # Downloads the image locally for model prediction

    try:
        # Runs prediction in a separate thread so the bot stays responsive
        result = await asyncio.to_thread(predict_waste, temp_path)
        confidence_pct = result["confidence"] * 100  # Converts 0-1 probability into percentage

        message = (
            f"**Detected Waste:** {result['waste_type']} ({confidence_pct:.1f}% confidence)\n"
            f"**Where It Goes:** {result['destination']}\n"
            f"**Did You Know?** {result['fact']}"
        )
        await ctx.send(message)  # Sends the result with standard Discord line breaks (\n)
    finally:
        if os.path.exists(temp_path):  # Deletes the temporary file even if an error happens
            os.remove(temp_path)


# "\n" Used to separate lines
@bot.command()
async def help(ctx):
    help_message = (
        "**Climate & Waste Bot — Commands & Rules**\n"
        "• `!question` — Start a 5-question round on climate change. Answer with **A, B, C, or D**.\n"
        "• `!best` — Check your personal highest score.\n"
        "• `!lang tr` / `!lang en` — Switch your language between Turkish and English.\n"
        # Lists the new waste-scanning command in help
        "• `!scan` — Upload a waste photo with this command to identify the material, see where it goes, and get a random recycling fact.\n"
        "• `!help` — Show this command list.\n\n"
        "**How the Quiz Works**\n"
        "• Each correct answer gives **+10 points** and levels you up.\n"
        "• Time gets shorter as your level increases (minimum **10 seconds**).\n"
        "• Every question shares a short **information** note after you answer or time runs out."
    )
    await ctx.send(help_message)
 

#Bot token to start the bot (ofcourse)
bot.run("BOT_TOKEN")
