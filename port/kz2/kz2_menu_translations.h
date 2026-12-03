/* SPDX-License-Identifier: MIT */
#pragma once

#include <string>
#include <string_view>

namespace kz2mt {

struct MenuLanguage {
    std::string_view code;

    MenuLanguage(bool spanish) : code(spanish ? "es" : "en") {}
    MenuLanguage(const std::string& value) : code(value) {}
    MenuLanguage(const char* value) : code(value) {}
    MenuLanguage(std::string_view value) : code(value) {}
};

inline constexpr std::string_view menu_locales[] = {
    "da", "de", "fi", "fr", "it", "ja", "ko", "nl", "no", "pl", "pt", "ru", "sv", "zh-cn", "zh-hk"
};

struct MenuTranslation {
    std::string_view key;
    const char* text[sizeof menu_locales / sizeof menu_locales[0]];
};

// Port-authored strings only. English (both variants) and Spanish are supplied by the call sites.
// Values in each row follow menu_locales.
inline constexpr MenuTranslation menu_translations[] = {
    {"AUDIO OUTPUT (NEXT START)", {
        "Lydudgang (ved genstart)", "Audioausgabe (beim Neustart)", "Äänilähtö (uudelleenkäynnistyksessä)", "Sortie audio (au redémarrage)", "Uscita audio (al riavvio)",
        "音声出力（再起動時）", "오디오 출력 (재시작 시)", "Audio-uitvoer (na herstart)", "Lydutgang (ved omstart)", "Wyjście audio (po restarcie)",
        "Saída de áudio (ao reiniciar)", "Аудиовыход (после перезапуска)", "Ljudutgång (vid omstart)", "音频输出（重启后生效）", "音訊輸出（重新啟動後生效）"}},
    {"AUTO", {
        "Auto", "Auto", "Autom.", "Auto", "Auto",
        "自動", "자동", "Auto", "Auto", "Auto",
        "Auto", "Авто", "Auto", "自动", "自動"}},
    {"EXIT TO DESKTOP", {
        "Afslut til skrivebordet", "Zum Desktop beenden", "Poistu työpöydälle", "Quitter vers le bureau", "Esci al desktop",
        "デスクトップに戻る", "바탕 화면으로 나가기", "Afsluiten naar bureaublad", "Avslutt til skrivebordet", "Wyjdź do pulpitu",
        "Sair para o ambiente de trabalho", "Выйти на рабочий стол", "Avsluta till skrivbordet", "退出到桌面", "離開至桌面"}},
    {"Exit the game and return to the desktop?", {
        "Vil du afslutte spillet og vende tilbage til skrivebordet?", "Spiel beenden und zum Desktop zurückkehren?", "Lopetetaanko peli ja palataanko työpöydälle?", "Quitter le jeu et revenir au bureau ?", "Uscire dal gioco e tornare al desktop?",
        "ゲームを終了してデスクトップに戻りますか？", "게임을 종료하고 바탕 화면으로 돌아갈까요?", "Spel afsluiten en terugkeren naar het bureaublad?", "Vil du avslutte spillet og gå tilbake til skrivebordet?", "Zakończyć grę i wrócić do pulpitu?",
        "Sair do jogo e voltar ao ambiente de trabalho?", "Выйти из игры и вернуться на рабочий стол?", "Avsluta spelet och återgå till skrivbordet?", "退出游戏并返回桌面吗？", "是否離開遊戲並返回桌面？"}},
    {"Close the game and return to the desktop", {
        "Luk spillet og vend tilbage til skrivebordet", "Spiel schließen und zum Desktop zurückkehren", "Sulje peli ja palaa työpöydälle", "Fermer le jeu et revenir au bureau", "Chiudi il gioco e torna al desktop",
        "ゲームを終了してデスクトップに戻ります", "게임을 종료하고 바탕 화면으로 돌아갑니다", "Sluit het spel en keer terug naar het bureaublad", "Lukk spillet og gå tilbake til skrivebordet", "Zamknij grę i wróć do pulpitu",
        "Fecha o jogo e volta ao ambiente de trabalho", "Закрыть игру и вернуться на рабочий стол", "Stäng spelet och återgå till skrivbordet", "关闭游戏并返回桌面", "關閉遊戲並返回桌面"}},
    {"KEYBOARD AND MOUSE", {
        "Tastatur og mus", "Tastatur und Maus", "Näppäimistö ja hiiri", "Clavier et souris", "Tastiera e mouse",
        "キーボードとマウス", "키보드 및 마우스", "Toetsenbord en muis", "Tastatur og mus", "Klawiatura i mysz",
        "Teclado e rato", "Клавиатура и мышь", "Tangentbord och mus", "键盘和鼠标", "鍵盤和滑鼠"}},
    {"Change the keyboard and mouse controls", {
        "Skift tastatur- og musekontroller", "Tastatur- und Maussteuerung ändern", "Muuta näppäimistö- ja hiiriohjausta", "Modifier les commandes clavier et souris", "Modifica i comandi di tastiera e mouse",
        "キーボードとマウスの操作を変更します", "키보드 및 마우스 조작 설정을 변경합니다", "Wijzig de bediening met toetsenbord en muis", "Endre tastatur- og musekontroller", "Zmień sterowanie klawiaturą i myszą",
        "Altera os controlos do teclado e do rato", "Изменить управление клавиатурой и мышью", "Ändra styrningen för tangentbord och mus", "更改键盘和鼠标操作", "更改鍵盤和滑鼠操作"}},
    {"MOUSE SETTINGS", {
        "Museindstillinger", "Mauseinstellungen", "Hiiren asetukset", "Réglages de la souris", "Impostazioni del mouse",
        "マウス設定", "마우스 설정", "Muisinstellingen", "Museinnstillinger", "Ustawienia myszy",
        "Definições do rato", "Настройки мыши", "Musinställningar", "鼠标设置", "滑鼠設定"}},
    {"ASSIGN KEYS AND BUTTONS", {
        "Tildel taster og knapper", "Tasten und Maustasten belegen", "Määritä näppäimet ja painikkeet", "Attribuer les touches et boutons", "Assegna tasti e pulsanti",
        "キーとボタンの割り当て", "키와 버튼 지정", "Toetsen en knoppen toewijzen", "Tilordne taster og knapper", "Przypisz klawisze i przyciski",
        "Atribuir teclas e botões", "Назначить клавиши и кнопки", "Tilldela tangenter och knappar", "分配按键和鼠标按钮", "指定按鍵和滑鼠按鈕"}},
    {"LANGUAGE", {
        "Sprog", "Sprache", "Kieli", "Langue", "Lingua",
        "言語", "언어", "Taal", "Språk", "Język",
        "Idioma", "Язык", "Språk", "语言", "語言"}},
    {"Choose the game language", {
        "Vælg spillets sprog", "Spielsprache auswählen", "Valitse pelin kieli", "Choisir la langue du jeu", "Scegli la lingua del gioco",
        "ゲームの言語を選択します", "게임 언어를 선택합니다", "Kies de taal van het spel", "Velg språk for spillet", "Wybierz język gry",
        "Escolhe o idioma do jogo", "Выбрать язык игры", "Välj spelets språk", "选择游戏语言", "選擇遊戲語言"}},
    {"INPUT", {
        "Input", "Eingabe", "Syöte", "Entrée", "Input",
        "入力", "입력", "Invoer", "Inndata", "Wejście",
        "Entrada", "Ввод", "Inmatning", "输入", "輸入"}},
    {"FUNCTION", {
        "Funktion", "Funktion", "Toiminto", "Fonction", "Funzione",
        "機能", "기능", "Functie", "Funksjon", "Funkcja",
        "Função", "Действие", "Funktion", "功能", "功能"}},
    {"KEY", {
        "Tast", "Taste", "Näppäin", "Touche", "Tasto",
        "キー", "키", "Toets", "Tast", "Klawisz",
        "Tecla", "Клавиша", "Tangent", "按键", "按鍵"}},
    {"2ND KEY", {
        "2. tast", "2. Taste", "2. näppäin", "2e touche", "2º tasto",
        "第2キー", "보조 키", "2e toets", "2. tast", "2. klawisz",
        "2.ª tecla", "2-я клавиша", "2:a tangent", "第二按键", "第二按鍵"}},
    {"RESTORE DEFAULT BINDINGS", {
        "Gendan standardtildelinger", "Standardbelegung wiederherstellen", "Palauta oletusnäppäimet", "Rétablir les commandes par défaut", "Ripristina assegnazioni predefinite",
        "割り当てを初期化", "기본 키 설정 복원", "Standaardtoewijzingen herstellen", "Gjenopprett standardtilordninger", "Przywróć domyślne przypisania",
        "Repor atribuições predefinidas", "Сбросить назначения", "Återställ standardtilldelningar", "恢复默认键位", "還原預設鍵位"}},
    {"RESTORE DEFAULTS", {
        "Gendan standarder", "Standardwerte wiederherstellen", "Palauta oletukset", "Rétablir les réglages par défaut", "Ripristina impostazioni predefinite",
        "初期設定に戻す", "기본값 복원", "Standaardwaarden herstellen", "Gjenopprett standarder", "Przywróć ustawienia domyślne",
        "Repor predefinições", "Восстановить настройки", "Återställ standardvärden", "恢复默认设置", "還原預設設定"}},
    {"HIP-FIRE SENSITIVITY", {
        "Følsomhed fra hoften", "Empfindlichkeit aus der Hüfte", "Herkkyys lonkalta", "Sensibilité au jugé", "Sensibilità senza mira",
        "腰だめ時の感度", "비조준 감도", "Gevoeligheid vanuit de heup", "Følsomhet fra hofta", "Czułość bez celowania",
        "Sensibilidade sem apontar", "Чувствительность без прицела", "Känslighet från höften", "腰射灵敏度", "腰射靈敏度"}},
    {"AIMED SENSITIVITY", {
        "Følsomhed ved sigte", "Empfindlichkeit beim Zielen", "Herkkyys tähdätessä", "Sensibilité en visée", "Sensibilità in mira",
        "照準時の感度", "조준 감도", "Gevoeligheid bij richten", "Følsomhet ved sikting", "Czułość podczas celowania",
        "Sensibilidade ao apontar", "Чувствительность прицела", "Känslighet vid siktning", "瞄准灵敏度", "瞄準靈敏度"}},
    {"INVERT Y AXIS", {
        "Vend Y-aksen", "Y-Achse umkehren", "Käännä Y-akseli", "Inverser l’axe Y", "Inverti asse Y",
        "Y軸を反転", "Y축 반전", "Y-as omkeren", "Inverter Y-aksen", "Odwróć oś Y",
        "Inverter eixo Y", "Инверсия оси Y", "Invertera Y-axeln", "反转 Y 轴", "反轉 Y 軸"}},
    {"YES", {
        "Ja", "Ja", "Kyllä", "Oui", "Sì",
        "はい", "예", "Ja", "Ja", "Tak",
        "Sim", "Да", "Ja", "是", "是"}},
    {"NO", {
        "Nej", "Nein", "Ei", "Non", "No",
        "いいえ", "아니요", "Nee", "Nei", "Nie",
        "Não", "Нет", "Nej", "否", "否"}},
    {"OFF", {
        "Fra", "Aus", "Pois", "Désactivé", "Disattivato",
        "オフ", "끔", "Uit", "Av", "Wył.",
        "Desativado", "Выкл.", "Av", "关闭", "關閉"}},
    {"ON", {
        "Til", "Ein", "Päällä", "Activé", "Attivato",
        "オン", "켬", "Aan", "På", "Wł.",
        "Ativado", "Вкл.", "På", "开启", "開啟"}},
    {"Wheel Up", {
        "Hjul op", "Mausrad hoch", "Rulla ylös", "Molette haut", "Rotella su",
        "ホイール上", "휠 위로", "Muiswiel omhoog", "Hjul opp", "Rolka w górę",
        "Roda para cima", "Колесо вверх", "Hjul upp", "滚轮向上", "滾輪向上"}},
    {"Wheel Down", {
        "Hjul ned", "Mausrad runter", "Rulla alas", "Molette bas", "Rotella giù",
        "ホイール下", "휠 아래로", "Muiswiel omlaag", "Hjul ned", "Rolka w dół",
        "Roda para baixo", "Колесо вниз", "Hjul ned", "滚轮向下", "滾輪向下"}},
    {"FIELD OF VIEW", {
        "Synsfelt", "Sichtfeld", "Näkökenttä", "Champ de vision", "Campo visivo",
        "視野角", "시야각", "Gezichtsveld", "Synsfelt", "Pole widzenia",
        "Campo de visão", "Поле зрения", "Synfält", "视野", "視野"}},
    {"UPSCALING", {
        "Opskalering", "Hochskalierung", "Skaalaus", "Mise à l’échelle", "Upscaling",
        "アップスケーリング", "업스케일링", "Opschalen", "Oppskalering", "Skalowanie obrazu",
        "Aumento de resolução", "Масштабирование", "Uppskalning", "图像升频", "影像升頻"}},
    {"SHARPNESS", {
        "Skarphed", "Schärfe", "Terävyys", "Netteté", "Nitidezza",
        "シャープネス", "선명도", "Scherpte", "Skarphet", "Ostrość",
        "Nitidez", "Резкость", "Skärpa", "锐度", "銳利度"}},
    {"VSYNC", {
        "Lodret synkronisering", "Vertikale Synchronisation", "Pystytahdistus", "Synchronisation verticale", "Sincronizzazione verticale",
        "垂直同期", "수직 동기화", "Verticale synchronisatie", "Vertikal synkronisering", "Synchronizacja pionowa",
        "Sincronização vertical", "Вертикальная синхронизация", "Vertikal synkronisering", "垂直同步", "垂直同步"}},
    {"SKIP INTRO (NEXT START)", {
        "Spring intro over (ved genstart)", "Intro überspringen (beim Neustart)", "Ohita intro (uudelleenkäynnistyksessä)", "Ignorer l’intro (au redémarrage)", "Salta introduzione (al riavvio)",
        "イントロをスキップ（再起動時）", "인트로 건너뛰기 (재시작 시)", "Intro overslaan (na herstart)", "Hopp over intro (ved omstart)", "Pomiń intro (po restarcie)",
        "Saltar introdução (ao reiniciar)", "Пропустить вступление (при перезапуске)", "Hoppa över intro (vid omstart)", "跳过开场动画（重启后生效）", "略過開場動畫（重新啟動後生效）"}},
    {"SELECT", {
        "Vælg", "Auswählen", "Valitse", "Sélectionner", "Seleziona",
        "選択", "선택", "Selecteren", "Velg", "Wybierz",
        "Selecionar", "Выбрать", "Välj", "选择", "選擇"}},
    {"BACK", {
        "Tilbage", "Zurück", "Takaisin", "Retour", "Indietro",
        "戻る", "뒤로", "Terug", "Tilbake", "Wstecz",
        "Voltar", "Назад", "Tillbaka", "返回", "返回"}},
    {"NAVIGATE", {
        "Naviger", "Navigieren", "Selaa", "Parcourir", "Naviga",
        "移動", "이동", "Navigeren", "Naviger", "Nawiguj",
        "Navegar", "Перемещение", "Navigera", "导航", "瀏覽"}},
    {"Could not save the mouse settings.", {
        "Museindstillingerne kunne ikke gemmes.", "Die Mauseinstellungen konnten nicht gespeichert werden.", "Hiiren asetuksia ei voitu tallentaa.", "Impossible d’enregistrer les réglages de la souris.", "Impossibile salvare le impostazioni del mouse.",
        "マウス設定を保存できませんでした。", "마우스 설정을 저장하지 못했습니다.", "De muisinstellingen konden niet worden opgeslagen.", "Kunne ikke lagre museinnstillingene.", "Nie udało się zapisać ustawień myszy.",
        "Não foi possível guardar as definições do rato.", "Не удалось сохранить настройки мыши.", "Musinställningarna kunde inte sparas.", "无法保存鼠标设置。", "無法儲存滑鼠設定。"}},
    {"objective / scope zoom", {
        "Mål / sigtezoom", "Ziel / Visierzoom", "Tavoite / tähtäimen zoomaus", "Objectif / zoom de la lunette", "Obiettivo / zoom mirino",
        "目標／スコープ倍率", "목표 / 조준경 확대", "Doel / vizierzoom", "Mål / siktezoom", "Cel / zoom lunety",
        "Objetivo / zoom da mira", "Задача / зум прицела", "Mål / sikteszoom", "目标／瞄准镜变焦", "目標／瞄準鏡變焦"}},
    {"select grenade", {
        "Vælg granat", "Granate wählen", "Valitse kranaatti", "Choisir la grenade", "Seleziona granata",
        "グレネードを選択", "수류탄 선택", "Granaat kiezen", "Velg granat", "Wybierz granat",
        "Selecionar granada", "Выбрать гранату", "Välj granat", "选择手榴弹", "選擇手榴彈"}},
    {"select lightning grenade", {
        "Vælg elektrisk granat", "Elektrogranate wählen", "Valitse sähkökranaatti", "Choisir la grenade électrique", "Seleziona granata elettrica",
        "電撃グレネードを選択", "전기 수류탄 선택", "Elektrische granaat kiezen", "Velg elektrisk granat", "Wybierz granat elektryczny",
        "Selecionar granada elétrica", "Выбрать электрогранату", "Välj elgranat", "选择电击手榴弹", "選擇電擊手榴彈"}},
    {"select combat knife", {
        "Vælg kampkniv", "Kampfmesser wählen", "Valitse taisteluveitsi", "Choisir le couteau de combat", "Seleziona coltello da combattimento",
        "コンバットナイフを選択", "전투 나이프 선택", "Gevechtsmes kiezen", "Velg kampkniv", "Wybierz nóż bojowy",
        "Selecionar faca de combate", "Выбрать боевой нож", "Välj stridskniv", "选择战斗刀", "選擇戰鬥刀"}},
    {"jump, vault; menu accept", {
        "Hop / bekræft", "Springen / bestätigen", "Hyppää / hyväksy", "Sauter / valider", "Salta / conferma",
        "ジャンプ／決定", "점프 / 확인", "Springen / bevestigen", "Hopp / bekreft", "Skok / zatwierdź",
        "Saltar / confirmar", "Прыжок / принять", "Hoppa / bekräfta", "跳跃／确认", "跳躍／確認"}},
    {"use; menu back", {
        "Brug / tilbage", "Benutzen / zurück", "Käytä / takaisin", "Utiliser / retour", "Usa / indietro",
        "使用／戻る", "사용 / 뒤로", "Gebruiken / terug", "Bruk / tilbake", "Użyj / wstecz",
        "Usar / voltar", "Использовать / назад", "Använd / tillbaka", "使用／返回", "使用／返回"}},
    {"reload, pick up weapon", {
        "Genlad / saml op (hold)", "Nachladen / aufheben (halten)", "Lataa / poimi (pidä)", "Recharger / ramasser (maintenir)", "Ricarica / raccogli (tieni premuto)",
        "リロード／拾う（長押し）", "재장전 / 줍기 (길게 누름)", "Herladen / oppakken (vasthouden)", "Lad om / plukk opp (hold)", "Przeładuj / podnieś (przytrzymaj)",
        "Recarregar / apanhar (manter)", "Перезарядить / подобрать (удерж.)", "Ladda om / plocka upp (håll)", "换弹／拾取（长按）", "換彈／拾取（長按）"}},
    {"next weapon", {
        "Næste våben", "Nächste Waffe", "Seuraava ase", "Arme suivante", "Arma successiva",
        "次の武器", "다음 무기", "Volgend wapen", "Neste våpen", "Następna broń",
        "Arma seguinte", "Следующее оружие", "Nästa vapen", "下一件武器", "下一件武器"}},
    {"close combat", {
        "Nærkamp", "Nahkampf", "Lähitaistelu", "Corps à corps", "Corpo a corpo",
        "近接攻撃", "근접 공격", "Gevecht van dichtbij", "Nærkamp", "Walka wręcz",
        "Combate corpo a corpo", "Ближний бой", "Närstrid", "近战", "近戰"}},
    {"fire", {
        "Skyd", "Feuern", "Ammu", "Tirer", "Spara",
        "射撃", "발사", "Vuren", "Skyt", "Strzał",
        "Disparar", "Стрелять", "Skjut", "射击", "射擊"}},
    {"crouch, cover", {
        "Duk / søg dækning", "Ducken / in Deckung gehen", "Kyykisty / suojaudu", "S’accroupir / se couvrir", "Abbassati / mettiti al riparo",
        "しゃがむ／カバー", "앉기 / 엄폐", "Bukken / dekking zoeken", "Dukk / søk dekning", "Kucnij / schowaj się",
        "Agachar / abrigar-se", "Присесть / укрыться", "Huka / ta skydd", "蹲下／掩护", "蹲下／掩護"}},
    {"throw grenade", {
        "Kast granat", "Granate werfen", "Heitä kranaatti", "Lancer une grenade", "Lancia granata",
        "グレネードを投げる", "수류탄 투척", "Granaat gooien", "Kast granat", "Rzuć granat",
        "Lançar granada", "Бросить гранату", "Kasta granat", "投掷手榴弹", "投擲手榴彈"}},
    {"sprint (hold)", {
        "Sprint (hold)", "Sprinten (halten)", "Juokse (pidä)", "Sprinter (maintenir)", "Scatta (tieni premuto)",
        "ダッシュ（長押し）", "달리기 (길게 누름)", "Sprinten (vasthouden)", "Sprint (hold)", "Sprint (przytrzymaj)",
        "Correr (manter)", "Спринт (удерживать)", "Sprinta (håll)", "冲刺（长按）", "衝刺（長按）"}},
    {"zoom / flashlight", {
        "Zoom / lygte", "Zoom / Taschenlampe", "Zoomaus / taskulamppu", "Zoom / lampe torche", "Zoom / torcia",
        "ズーム／ライト", "확대 / 손전등", "Zoom / zaklamp", "Zoom / lommelykt", "Zoom / latarka",
        "Zoom / lanterna", "Зум / фонарь", "Zoom / ficklampa", "变焦／手电筒", "變焦／電筒"}},
    {"pause menu", {
        "Pause", "Pause", "Tauko", "Pause", "Pausa",
        "ポーズ", "일시 정지", "Pauze", "Pause", "Pauza",
        "Pausa", "Пауза", "Paus", "暂停", "暫停"}},
    {"select", {
        "Vælg", "Auswählen", "Valitse", "Sélectionner", "Seleziona",
        "選択", "선택", "Selecteren", "Velg", "Wybierz",
        "Selecionar", "Выбрать", "Välj", "选择", "選擇"}},
    {"move forward (left stick up)", {
        "Gå frem", "Vorwärts", "Eteenpäin", "Avancer", "Avanza",
        "前進", "앞으로 이동", "Vooruit", "Gå fram", "Ruch do przodu",
        "Avançar", "Идти вперёд", "Gå framåt", "前进", "前進"}},
    {"move back", {
        "Gå tilbage", "Rückwärts", "Taaksepäin", "Reculer", "Indietreggia",
        "後退", "뒤로 이동", "Achteruit", "Gå tilbake", "Ruch do tyłu",
        "Recuar", "Идти назад", "Gå bakåt", "后退", "後退"}},
    {"strafe left", {
        "Gå til venstre", "Seitwärts links", "Sivuaskel vasemmalle", "Se décaler à gauche", "Spostati a sinistra",
        "左に移動", "왼쪽으로 이동", "Zijwaarts links", "Gå til venstre", "Krok w lewo",
        "Deslocar para a esquerda", "Шаг влево", "Gå åt vänster", "向左移动", "向左移動"}},
    {"strafe right", {
        "Gå til højre", "Seitwärts rechts", "Sivuaskel oikealle", "Se décaler à droite", "Spostati a destra",
        "右に移動", "오른쪽으로 이동", "Zijwaarts rechts", "Gå til høyre", "Krok w prawo",
        "Deslocar para a direita", "Шаг вправо", "Gå åt höger", "向右移动", "向右移動"}},
    {"look up (right stick up)", {
        "Se op", "Nach oben schauen", "Katso ylös", "Regarder en haut", "Guarda in alto",
        "上を見る", "위 보기", "Omhoog kijken", "Se opp", "Spójrz w górę",
        "Olhar para cima", "Смотреть вверх", "Titta upp", "向上看", "向上看"}},
    {"look down", {
        "Se ned", "Nach unten schauen", "Katso alas", "Regarder en bas", "Guarda in basso",
        "下を見る", "아래 보기", "Omlaag kijken", "Se ned", "Spójrz w dół",
        "Olhar para baixo", "Смотреть вниз", "Titta ned", "向下看", "向下看"}},
    {"turn left", {
        "Drej til venstre", "Links drehen", "Käänny vasemmalle", "Tourner à gauche", "Gira a sinistra",
        "左を向く", "왼쪽으로 돌기", "Links draaien", "Snu til venstre", "Obrót w lewo",
        "Virar à esquerda", "Повернуть влево", "Vänd åt vänster", "向左转", "向左轉"}},
    {"turn right", {
        "Drej til højre", "Rechts drehen", "Käänny oikealle", "Tourner à droite", "Gira a destra",
        "右を向く", "오른쪽으로 돌기", "Rechts draaien", "Snu til høyre", "Obrót w prawo",
        "Virar à direita", "Повернуть вправо", "Vänd åt höger", "向右转", "向右轉"}},
    {"drive forward", {
        "Kør frem", "Vorwärts fahren", "Aja eteen", "Avancer", "Avanza",
        "前進", "전진", "Vooruit rijden", "Kjør fram", "Jedź do przodu",
        "Avançar", "Ехать вперёд", "Kör framåt", "向前驾驶", "向前駕駛"}},
    {"reverse", {
        "Bak", "Rückwärts fahren", "Peruuta", "Faire marche arrière", "Retromarcia",
        "後退", "후진", "Achteruit rijden", "Rygg", "Cofnij",
        "Marcha-atrás", "Задний ход", "Backa", "倒车", "倒車"}},
    {"steer left", {
        "Styr til venstre", "Nach links lenken", "Ohjaa vasemmalle", "Braquer à gauche", "Sterza a sinistra",

        "左に旋回", "좌회전", "Links sturen", "Styr til venstre", "Skręć w lewo",
        "Virar à esquerda", "Рулить влево", "Styr åt vänster", "向左转向", "向左轉向"}},
    {"steer right", {
        "Styr til højre", "Nach rechts lenken", "Ohjaa oikealle", "Braquer à droite", "Sterza a destra",
        "右に旋回", "우회전", "Rechts sturen", "Styr til høyre", "Skręć w prawo",
        "Virar à direita", "Рулить вправо", "Styr åt höger", "向右转向", "向右轉向"}},
    {"fire cannon", {
        "Skyd med kanon", "Kanone abfeuern", "Ammu tykillä", "Tirer au canon", "Spara col cannone",
        "主砲を撃つ", "주포 발사", "Kanon afvuren", "Skyt med kanon", "Strzel z działa",
        "Disparar o canhão", "Выстрел из пушки", "Avfyra kanonen", "发射主炮", "發射主炮"}},
    {"fire machine gun", {
        "Skyd med maskingevær", "MG abfeuern", "Ammu konekiväärillä", "Tirer à la mitrailleuse", "Spara con la mitragliatrice",
        "機銃を撃つ", "기관총 발사", "Mitrailleur afvuren", "Skyt med maskingevær", "Strzel z karabinu maszynowego",
        "Disparar a metralhadora", "Стрелять из пулемёта", "Avfyra kulsprutan", "机枪射击", "機槍射擊"}},
    {"zoom", {
        "Zoom", "Zoom", "Zoomaus", "Zoom", "Zoom",
        "ズーム", "확대", "Zoom", "Zoom", "Zoom",
        "Zoom", "Зум", "Zoom", "变焦", "變焦"}},
    {"D-PAD UP", {
        "Retningsknap op", "Steuerkreuz oben", "Suuntanäppäin ylös", "Croix dir. haut", "Croce dir. su",
        "方向キー上", "방향키 위", "Richtingsknop omhoog", "Retningsknapp opp", "Krzyżak góra",
        "Direcional cima", "Крестовина вверх", "Styrkors upp", "方向键上", "方向鍵上"}},
    {"D-PAD DOWN", {
        "Retningsknap ned", "Steuerkreuz unten", "Suuntanäppäin alas", "Croix dir. bas", "Croce dir. giù",
        "方向キー下", "방향키 아래", "Richtingsknop omlaag", "Retningsknapp ned", "Krzyżak dół",
        "Direcional baixo", "Крестовина вниз", "Styrkors ned", "方向键下", "方向鍵下"}},
    {"D-PAD LEFT", {
        "Retningsknap venstre", "Steuerkreuz links", "Suuntanäppäin vasemmalle", "Croix dir. gauche", "Croce dir. sinistra",
        "方向キー左", "방향키 왼쪽", "Richtingsknop links", "Retningsknapp venstre", "Krzyżak lewo",
        "Direcional esquerda", "Крестовина влево", "Styrkors vänster", "方向键左", "方向鍵左"}},
    {"D-PAD RIGHT", {
        "Retningsknap højre", "Steuerkreuz rechts", "Suuntanäppäin oikealle", "Croix dir. droite", "Croce dir. destra",
        "方向キー右", "방향키 오른쪽", "Richtingsknop rechts", "Retningsknapp høyre", "Krzyżak prawo",
        "Direcional direita", "Крестовина вправо", "Styrkors höger", "方向键右", "方向鍵右"}},
    {"CROSS", {
        "Kryds", "Kreuz", "Risti", "Croix", "Croce",
        "バツ", "가위표", "Kruis", "Kryss", "Krzyżyk",
        "Cruz", "Крест", "Kryss", "叉形键", "交叉鍵"}},
    {"CIRCLE", {
        "Cirkel", "Kreis", "Ympyrä", "Rond", "Cerchio",
        "マル", "동그라미", "Cirkel", "Sirkel", "Kółko",
        "Círculo", "Круг", "Cirkel", "圆形键", "圓形鍵"}},
    {"SQUARE", {
        "Firkant", "Quadrat", "Neliö", "Carré", "Quadrato",
        "四角", "네모", "Vierkant", "Firkant", "Kwadrat",
        "Quadrado", "Квадрат", "Fyrkant", "方形键", "方形鍵"}},
    {"TRIANGLE", {
        "Trekant", "Dreieck", "Kolmio", "Triangle", "Triangolo",
        "三角", "세모", "Driehoek", "Trekant", "Trójkąt",
        "Triângulo", "Треугольник", "Triangel", "三角键", "三角鍵"}},
    {"LEFT STICK UP", {
        "Venstre pind op", "Linker Stick oben", "Vasen sauva ylös", "Stick gauche haut", "Levetta sinistra su",
        "左スティック上", "왼쪽 스틱 위", "Linkerstick omhoog", "Venstre spak opp", "Lewy drążek góra",
        "Manípulo esq. cima", "Левый стик вверх", "Vänster spak upp", "左摇杆上", "左搖桿上"}},
    {"LEFT STICK DOWN", {
        "Venstre pind ned", "Linker Stick unten", "Vasen sauva alas", "Stick gauche bas", "Levetta sinistra giù",
        "左スティック下", "왼쪽 스틱 아래", "Linkerstick omlaag", "Venstre spak ned", "Lewy drążek dół",
        "Manípulo esq. baixo", "Левый стик вниз", "Vänster spak ned", "左摇杆下", "左搖桿下"}},
    {"LEFT STICK LEFT", {
        "Venstre pind venstre", "Linker Stick links", "Vasen sauva vasemmalle", "Stick gauche gauche", "Levetta sinistra verso sinistra",
        "左スティック左", "왼쪽 스틱 왼쪽", "Linkerstick links", "Venstre spak venstre", "Lewy drążek lewo",
        "Manípulo esq. esquerda", "Левый стик влево", "Vänster spak vänster", "左摇杆左", "左搖桿左"}},
    {"LEFT STICK RIGHT", {
        "Venstre pind højre", "Linker Stick rechts", "Vasen sauva oikealle", "Stick gauche droite", "Levetta sinistra verso destra",
        "左スティック右", "왼쪽 스틱 오른쪽", "Linkerstick rechts", "Venstre spak høyre", "Lewy drążek prawo",
        "Manípulo esq. direita", "Левый стик вправо", "Vänster spak höger", "左摇杆右", "左搖桿右"}},
    {"RIGHT STICK UP", {
        "Højre pind op", "Rechter Stick oben", "Oikea sauva ylös", "Stick droit haut", "Levetta destra su",
        "右スティック上", "오른쪽 스틱 위", "Rechterstick omhoog", "Høyre spak opp", "Prawy drążek góra",
        "Manípulo dir. cima", "Правый стик вверх", "Höger spak upp", "右摇杆上", "右搖桿上"}},
    {"RIGHT STICK DOWN", {
        "Højre pind ned", "Rechter Stick unten", "Oikea sauva alas", "Stick droit bas", "Levetta destra giù",
        "右スティック下", "오른쪽 스틱 아래", "Rechterstick omlaag", "Høyre spak ned", "Prawy drążek dół",
        "Manípulo dir. baixo", "Правый стик вниз", "Höger spak ned", "右摇杆下", "右搖桿下"}},
    {"RIGHT STICK LEFT", {
        "Højre pind venstre", "Rechter Stick links", "Oikea sauva vasemmalle", "Stick droit gauche", "Levetta destra verso sinistra",
        "右スティック左", "오른쪽 스틱 왼쪽", "Rechterstick links", "Høyre spak venstre", "Prawy drążek lewo",
        "Manípulo dir. esquerda", "Правый стик влево", "Höger spak vänster", "右摇杆左", "右搖桿左"}},
    {"RIGHT STICK RIGHT", {
        "Højre pind højre", "Rechter Stick rechts", "Oikea sauva oikealle", "Stick droit droite", "Levetta destra verso destra",
        "右スティック右", "오른쪽 스틱 오른쪽", "Rechterstick rechts", "Høyre spak høyre", "Prawy drążek prawo",
        "Manípulo dir. direita", "Правый стик вправо", "Höger spak höger", "右摇杆右", "右搖桿右"}},
    {"Press Enter again to restore all bindings.", {
        "Tryk Enter igen for at gendanne alle tildelinger.", "Erneut Eingabe drücken, um alle Belegungen zurückzusetzen.", "Palauta kaikki näppäimet painamalla Enteriä uudelleen.", "Appuyez de nouveau sur Entrée pour rétablir les commandes.", "Premi di nuovo Invio per ripristinare tutte le assegnazioni.",
        "もう一度 Enter を押すと、すべての割り当てを初期化します。", "Enter를 다시 눌러 모든 키 설정을 복원합니다.", "Druk nogmaals op Enter om alle toewijzingen te herstellen.", "Trykk Enter på nytt for å gjenopprette alle tilordninger.", "Naciśnij ponownie Enter, aby przywrócić wszystkie przypisania.",
        "Prime Enter outra vez para repor todas as atribuições.", "Нажмите Enter ещё раз, чтобы сбросить все назначения.", "Tryck på Enter igen för att återställa alla tilldelningar.", "再次按 Enter 恢复所有默认键位。", "再次按 Enter 還原所有預設鍵位。"}},
    {"Press a key, a mouse button or scroll. Esc cancels.", {
        "Tryk på en tast, en museknap, eller rul. Esc annullerer.", "Taste, Maustaste oder Mausrad betätigen. Esc bricht ab.", "Paina näppäintä tai hiiren painiketta tai pyöritä rullaa. Esc peruu.", "Appuyez sur une touche, un bouton ou la molette. Échap annule.", "Premi un tasto o un pulsante, oppure usa la rotella. Esc annulla.",
        "キー、マウスボタン、またはホイールを操作してください。Esc でキャンセル。", "키, 마우스 버튼 또는 휠을 조작하세요. Esc로 취소합니다.", "Druk op een toets of muisknop of scroll. Esc annuleert.", "Trykk en tast, en museknapp eller rull. Esc avbryter.", "Naciśnij klawisz lub przycisk myszy albo przewiń rolką. Esc anuluje.",
        "Prime uma tecla ou um botão, ou roda a roda do rato. Esc cancela.", "Нажмите клавишу, кнопку мыши или прокрутите колесо. Esc отменяет.", "Tryck på en tangent eller musknapp, eller rulla. Esc avbryter.", "按键盘键、鼠标按钮或滚动滚轮。按 Esc 取消。", "按鍵盤鍵、滑鼠按鈕或滾動滾輪。按 Esc 取消。"}},
    {"another action", {
        "en anden handling", "eine andere Aktion", "toinen toiminto", "une autre action", "un'altra azione",
        "別の操作", "다른 동작", "een andere actie", "en annen handling", "inna czynność",
        "outra ação", "другое действие", "en annan åtgärd", "其他操作", "其他操作"}},
    {" is already assigned to ", {
        " er allerede tildelt ", " ist bereits belegt mit: ", " on jo käytössä toiminnossa ", " est déjà attribué à : ", " è già assegnato a ",
        " の割り当て先：", "의 기존 지정: ", " is al toegewezen aan ", " er allerede tilordnet ", " jest już przypisany do: ",
        " já está atribuído a ", " уже назначено: ", " är redan tilldelad ", " 已分配给 ", " 已指定給 "}},
    {" is assigned twice. Select one slot to clear it.", {
        " er tildelt to gange. Vælg et felt, og ryd det.", " ist doppelt belegt. Ein Feld zum Löschen wählen.", " on käytössä kahdesti. Valitse poistettava paikka.", " est attribué deux fois. Choisissez une case à effacer.", " è assegnato due volte. Seleziona un campo da cancellare.",
        " は重複しています。消去する枠を選んでください。", "에 중복 지정이 있습니다. 지울 칸을 선택하세요.", " is dubbel toegewezen. Kies een veld om te wissen.", " er tilordnet to ganger. Velg et felt å tømme.", " ma dwa przypisania. Wybierz pole do wyczyszczenia.",
        " está atribuído duas vezes. Seleciona o campo a limpar.", " назначено дважды. Выберите ячейку для очистки.", " har dubbla tilldelningar. Välj ett fält att rensa.", " 重复分配。请选择一个要清除的栏位。", " 重複指定。請選擇一個要清除的欄位。"}},
    {"No input received.", {
        "Intet input registreret.", "Keine Eingabe erkannt.", "Syötettä ei havaittu.", "Aucune entrée détectée.", "Nessun input rilevato.",
        "入力がありません。", "입력이 감지되지 않았습니다.", "Geen invoer ontvangen.", "Ingen inndata registrert.", "Nie wykryto wejścia.",
        "Não foi detetada nenhuma entrada.", "Ввод не обнаружен.", "Ingen inmatning upptäcktes.", "未检测到输入。", "未偵測到輸入。"}},
    {"Choose the primary or secondary slot with Left / Right. Enter to assign.", {
        "Vælg felt med venstre / højre. Tryk Enter for at tildele.", "Mit links / rechts ein Feld wählen. Eingabe zum Belegen.", "Valitse kenttä vasemmalla tai oikealla. Määritä Enterillä.", "Choisissez une case avec gauche / droite. Entrée pour attribuer.", "Scegli il campo con sinistra / destra. Premi Invio per assegnare.",
        "左右で枠を選び、Enter で割り当てます。", "좌우로 칸을 선택하고 Enter로 지정합니다.", "Kies een veld met links / rechts. Druk op Enter om toe te wijzen.", "Velg felt med venstre / høyre. Trykk Enter for å tilordne.", "Wybierz pole lewo / prawo. Naciśnij Enter, aby przypisać.",
        "Escolhe um campo com esquerda / direita. Prime Enter para atribuir.", "Выберите ячейку кнопками влево / вправо. Enter для назначения.", "Välj fält med vänster / höger. Tryck Enter för att tilldela.", "按左／右键选择栏位，按 Enter 分配。", "按左／右鍵選擇欄位，按 Enter 指定。"}},
    {"Default bindings restored.", {
        "Standardtildelinger gendannet.", "Standardbelegung wiederhergestellt.", "Oletusnäppäimet palautettu.", "Commandes par défaut rétablies.", "Assegnazioni predefinite ripristinate.",
        "割り当てを初期化しました。", "기본 키 설정을 복원했습니다.", "Standaardtoewijzingen hersteld.", "Standardtilordninger gjenopprettet.", "Przywrócono domyślne przypisania.",
        "Atribuições predefinidas repostas.", "Назначения сброшены.", "Standardtilldelningarna återställdes.", "已恢复默认键位。", "已還原預設鍵位。"}},
    {"Ctrl + Enter: restore this slot. Shift + Enter: clear it.", {

        "Ctrl + Enter: gendan felt. Skift + Enter: ryd felt.", "Strg + Eingabe: Feld zurücksetzen. Umschalt + Eingabe: löschen.", "Ctrl + Enter: palauta. Vaihto + Enter: tyhjennä.", "Ctrl + Entrée : rétablir. Maj + Entrée : effacer.", "Ctrl + Invio: ripristina. Maiusc + Invio: cancella.",
        "Ctrl + Enter：元に戻す。Shift + Enter：消去。", "Ctrl + Enter: 복원. Shift + Enter: 지우기.", "Ctrl + Enter: herstellen. Shift + Enter: wissen.", "Ctrl + Enter: gjenopprett. Skift + Enter: tøm.", "Ctrl + Enter: przywróć. Shift + Enter: wyczyść.",
        "Ctrl + Enter: repor. Shift + Enter: limpar.", "Ctrl + Enter: восстановить. Shift + Enter: очистить.", "Ctrl + Enter: återställ. Skift + Enter: rensa.", "Ctrl + Enter：恢复。Shift + Enter：清除。", "Ctrl + Enter：還原。Shift + Enter：清除。"}},
    {"Space", {
        "Mellemrum", "Leertaste", "Välilyönti", "Espace", "Spazio",
        "スペース", "스페이스", "Spatie", "Mellomrom", "Spacja",
        "Espaço", "Пробел", "Blanksteg", "空格", "空格"}},
    {"Backspace", {
        "Tilbage", "Rücktaste", "Askelpalautin", "Retour arr.", "Canc. indietro",
        "バックスペース", "백스페이스", "Backspace", "Tilbake", "Cofnij",
        "Retrocesso", "Backspace", "Backsteg", "退格", "退格"}},
    {"Enter", {
        "Enter", "Eingabe", "Enter", "Entrée", "Invio",
        "Enter", "Enter", "Enter", "Enter", "Enter",
        "Enter", "Ввод", "Enter", "回车", "輸入"}},
    {"Caps Lock", {
        "Caps Lock", "Feststelltaste", "Caps Lock", "Verr. maj.", "Bloc Maiusc",
        "Caps Lock", "Caps Lock", "Caps Lock", "Caps Lock", "Caps Lock",
        "Caps Lock", "Caps Lock", "Caps Lock", "大写锁定", "大寫鎖定"}},
    {"Page Up", {
        "Side op", "Bild auf", "Sivu ylös", "Page préc.", "Pag Su",
        "ページ上", "페이지 위", "Pagina op", "Side opp", "Strona w górę",
        "Pág. acima", "Стр. вверх", "Sida upp", "向上翻页", "向上翻頁"}},
    {"Page Down", {
        "Side ned", "Bild ab", "Sivu alas", "Page suiv.", "Pag Giù",
        "ページ下", "페이지 아래", "Pagina neer", "Side ned", "Strona w dół",
        "Pág. abaixo", "Стр. вниз", "Sida ned", "向下翻页", "向下翻頁"}},
    {"Insert", {
        "Indsæt", "Einfg", "Lisää", "Inser", "Ins",
        "Insert", "Insert", "Invoegen", "Sett inn", "Wstaw",
        "Inserir", "Вставка", "Infoga", "插入", "插入"}},
    {"Delete", {
        "Slet", "Entf", "Poista", "Suppr", "Canc",
        "Delete", "Delete", "Verwijderen", "Slett", "Usuń",
        "Apagar", "Удалить", "Ta bort", "删除", "刪除"}},
    {"Home", {
        "Start", "Pos1", "Alku", "Début", "Inizio",
        "Home", "Home", "Begin", "Hjem", "Początek",
        "Início", "Начало", "Hem", "首位", "首頁"}},
    {"End", {
        "Slut", "Ende", "Loppu", "Fin", "Fine",
        "End", "End", "Einde", "Slutt", "Koniec",
        "Fim", "Конец", "Slut", "末位", "末頁"}},
    {"Left", {
        "Venstre", "Links", "Vasemmalle", "Gauche", "Sinistra",
        "左", "왼쪽", "Links", "Venstre", "Lewo",
        "Esquerda", "Влево", "Vänster", "左", "左"}},
    {"Up", {
        "Op", "Oben", "Ylös", "Haut", "Su",
        "上", "위", "Omhoog", "Opp", "Góra",
        "Cima", "Вверх", "Upp", "上", "上"}},
    {"Right", {
        "Højre", "Rechts", "Oikealle", "Droite", "Destra",
        "右", "오른쪽", "Rechts", "Høyre", "Prawo",
        "Direita", "Вправо", "Höger", "右", "右"}},
    {"Down", {
        "Ned", "Unten", "Alas", "Bas", "Giù",
        "下", "아래", "Omlaag", "Ned", "Dół",
        "Baixo", "Вниз", "Ned", "下", "下"}},
    {"L Shift", {
        "V. Skift", "L. Umschalt", "V. vaihto", "Maj G", "Maiusc sx",
        "左 Shift", "왼쪽 Shift", "L. Shift", "V. Skift", "L. Shift",
        "Shift esq.", "Лев. Shift", "V. Skift", "左 Shift", "左 Shift"}},
    {"R Shift", {
        "H. Skift", "R. Umschalt", "O. vaihto", "Maj D", "Maiusc dx",
        "右 Shift", "오른쪽 Shift", "R. Shift", "H. Skift", "P. Shift",
        "Shift dir.", "Прав. Shift", "H. Skift", "右 Shift", "右 Shift"}},
    {"L Ctrl", {
        "V. Ctrl", "L. Strg", "V. Ctrl", "Ctrl G", "Ctrl sx",
        "左 Ctrl", "왼쪽 Ctrl", "L. Ctrl", "V. Ctrl", "L. Ctrl",
        "Ctrl esq.", "Лев. Ctrl", "V. Ctrl", "左 Ctrl", "左 Ctrl"}},
    {"R Ctrl", {
        "H. Ctrl", "R. Strg", "O. Ctrl", "Ctrl D", "Ctrl dx",
        "右 Ctrl", "오른쪽 Ctrl", "R. Ctrl", "H. Ctrl", "P. Ctrl",
        "Ctrl dir.", "Прав. Ctrl", "H. Ctrl", "右 Ctrl", "右 Ctrl"}},
    {"L Alt", {
        "V. Alt", "L. Alt", "V. Alt", "Alt G", "Alt sx",
        "左 Alt", "왼쪽 Alt", "L. Alt", "V. Alt", "L. Alt",
        "Alt esq.", "Лев. Alt", "V. Alt", "左 Alt", "左 Alt"}},
    {"R Alt", {
        "H. Alt", "R. Alt", "O. Alt", "Alt D", "Alt dx",
        "右 Alt", "오른쪽 Alt", "R. Alt", "H. Alt", "P. Alt",
        "Alt dir.", "Прав. Alt", "H. Alt", "右 Alt", "右 Alt"}},
    {"Mouse ", {
        "Mus ", "Maus ", "Hiiri ", "Souris ", "Mouse ",
        "マウス ", "마우스 ", "Muis ", "Mus ", "Mysz ",
        "Rato ", "Мышь ", "Mus ", "鼠标 ", "滑鼠 "}},
    {"DEBUG OPTIONS", {
        "Fejlfindingsindstillinger", "Debug-Optionen", "Virheenjäljitysasetukset", "Options de débogage", "Opzioni di debug",
        "デバッグ設定", "디버그 옵션", "Debugopties", "Feilsøkingsvalg", "Opcje debugowania",
        "Opções de depuração", "Параметры отладки", "Felsökningsalternativ", "调试选项", "偵錯選項"}},
    {"Change campaign debug settings", {
        "Skift kampagnens fejlfindingsindstillinger", "Debug-Einstellungen der Kampagne ändern", "Muuta kampanjan virheenjäljitysasetuksia", "Modifier le débogage de la campagne", "Modifica il debug della campagna",
        "キャンペーンのデバッグ設定を変更します", "캠페인 디버그 설정을 변경합니다", "Wijzig de debuginstellingen voor de campagne", "Endre feilsøkingsinnstillingene for kampanjen", "Zmień ustawienia debugowania kampanii",
        "Altera as definições de depuração da campanha", "Изменить параметры отладки кампании", "Ändra kampanjens felsökningsinställningar", "更改战役调试设置", "更改戰役偵錯設定"}},
    {"GOD MODE", {
        "Gudtilstand", "Gottmodus", "Jumalatila", "Mode dieu", "Modalità dio",
        "無敵モード", "무적 모드", "Godmodus", "Gudemodus", "Tryb boga",
        "Modo deus", "Режим бога", "Gudläge", "无敌模式", "無敵模式"}},
    {"INFINITE AMMO", {
        "Ubegrænset ammunition", "Unendliche Munition", "Rajattomat ammukset", "Munitions illimitées", "Munizioni infinite",
        "弾薬無限", "무한 탄약", "Onbeperkte munitie", "Ubegrenset ammunisjon", "Nieskończona amunicja",
        "Munições infinitas", "Бесконечные боеприпасы", "Obegränsad ammunition", "无限弹药", "無限彈藥"}},
    {"INVULNERABLE", {
        "Usårlig", "Unverwundbar", "Haavoittumaton", "Invulnérable", "Invulnerabile",
        "無敵", "무적", "Onkwetsbaar", "Usårbar", "Niewrażliwość",
        "Invulnerável", "Неуязвимость", "Osårbar", "无敌", "無敵"}},
    {"ADJUST", {
        "Juster", "Anpassen", "Säädä", "Ajuster", "Regola",

        "調整", "조절", "Aanpassen", "Juster", "Dostosuj",
        "Ajustar", "Настроить", "Justera", "调整", "調整"}},
};

inline const char* tr(MenuLanguage language, const char* english, const char* spanish)
{
    if (language.code == "es") return spanish;
    std::string_view key = english;
    if (key == "Keyboard and mouse") key = "KEYBOARD AND MOUSE";
    if (key == "Mouse settings") key = "MOUSE SETTINGS";
    if (key == "Assign keys and buttons") key = "ASSIGN KEYS AND BUTTONS";
    for (size_t i = 0; i < sizeof menu_locales / sizeof menu_locales[0]; ++i) {
        if (menu_locales[i] != language.code) continue;
        for (const auto& entry : menu_translations)
            if (entry.key == key) return entry.text[i];
        break;
    }
    return english;
}

}  // namespace kz2mt
