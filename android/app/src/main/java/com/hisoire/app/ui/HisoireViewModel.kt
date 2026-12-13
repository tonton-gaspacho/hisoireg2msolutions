package com.hisoire.app.ui

import android.app.Application
import android.content.ComponentName
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.Player
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import com.hisoire.app.R
import com.hisoire.app.audio.PlaybackService
import com.hisoire.app.data.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class AppTab { LECTURE, PARENT, SETTINGS }
enum class UniverseTheme(val label: String) {
    MEDIEVAL("Médiéval"),
    SPACE("Espace"),
    NINJA("Ninja"),
    ADVENTURE("Aventure"),
    SUPERHERO("Super-Héros")
}

data class HisoireUiState(
    val activeTab: AppTab = AppTab.LECTURE,
    val showOnboarding: Boolean = false,
    val parentUnlocked: Boolean = false,
    val showPinModal: Boolean = false,
    val pendingTab: AppTab? = null,
    val pinCode: String = "1212",
    val universe: UniverseTheme = UniverseTheme.MEDIEVAL,
    val voice: String = "Fr_female",
    val speed: Float = 0.90f,
    val animationEnabled: Boolean = true,
    val duoMode: Boolean = false,
    val syncTextEnabled: Boolean = false,
    val serverUrl: String = "http://127.0.0.1:8000",

    val heroes: List<HeroDto> = DEFAULT_LOCAL_HEROES,
    val situations: List<SituationDto> = DEFAULT_LOCAL_SITUATIONS,
    val backoffice: List<BackofficeRowDto> = emptyList(),
    val activeFamilyId: String = "leo",
    val activeFamilyName: String = "Famille de Léo",
    val selectedSituationId: String = "leo_ch4",

    val chapterBadge: String = "Chapitre 1 · Léo",
    val chapterTitle: String = "Le mystère de la couronne disparue",
    val chapterHook: String = "« Regarde Tom ! La porte de la tour est entrouverte ! »",
    val previewBlocks: List<VoiceBlockDto> = LOCAL_LEO_TIMESTAMPS.map { VoiceBlockDto(it.voix, it.texte) },
    val timestamps: List<TimestampSegmentDto> = LOCAL_LEO_TIMESTAMPS,
    val reviewSummary: String = "",
    val letterUrl: String = "",
    val statusMessage: String = "",
    val feedbackReceipt: String = "",

    val isPlaying: Boolean = false,
    val positionMs: Long = 0L,
    val durationMs: Long = 33801L,
    val audioEngine: String = "Épisode 1 local"
)

data class DemoFamilyPreset(
    val id: String,
    val label: String,
    val familyName: String,
    val situationId: String,
    val universe: UniverseTheme,
    val rawResId: Int,
    val durationMs: Long,
    val badge: String,
    val title: String,
    val hook: String,
    val timestamps: List<TimestampSegmentDto>
)

private val DEFAULT_LOCAL_HEROES = listOf(
    HeroDto(
        id = "leo",
        prenom = "Léo",
        age = 6,
        classe = "CP",
        niveau_lecture = "Déchiffre des mots simples, syllabe par syllabe",
        apparence = "Cheveux bruns bouclés, lunettes rondes rouges, une dent en moins",
        caractere = "Prudent, curieux, pose mille questions",
        univers = "Médiéval",
        style_graphique = "BD européenne",
        proches = listOf("Sa maîtresse Mme Dupuis", "son copain Tom", "son chat Moustache"),
        gouts_enfant = "Châteaux forts, chevaliers, énigmes et animaux",
        valeurs_parent = "Entraide, curiosité et persévérance"
    ),
    HeroDto(
        id = "ines",
        prenom = "Inès",
        age = 7,
        classe = "CE1",
        niveau_lecture = "Lit des phrases courtes, lentement",
        apparence = "Cheveux noirs longs en tresse, taches de rousseur, salopette jaune",
        caractere = "Fonceuse, drôle, déteste perdre",
        univers = "Espace",
        style_graphique = "Comic US",
        proches = listOf("Sa grande sœur Lina", "son papi Jo"),
        gouts_enfant = "Fusées, robots, planètes mystérieuses",
        valeurs_parent = "Esprit d'équipe et fair-play"
    ),
    HeroDto(
        id = "sacha",
        prenom = "Sacha",
        age = 7,
        classe = "CE1",
        niveau_lecture = "Lit couramment, mais se décourage vite",
        apparence = "Cheveux blonds courts, pansement sur le genou, sweat à capuche vert",
        caractere = "Rêveur, inventif, ami des animaux",
        univers = "Ninja",
        style_graphique = "Manga",
        proches = listOf("Sa copine Zoé", "son chien Biscuit"),
        gouts_enfant = "Ninjas, cabanes secrètes, animaux fidèles",
        valeurs_parent = "Confiance en soi et calme"
    ),
    HeroDto(
        id = "nina",
        prenom = "Nina",
        age = 9,
        classe = "CM1",
        niveau_lecture = "Lit seule des textes courts, bute sur les mots longs",
        apparence = "Cheveux roux mi-longs, bandana bleu, sac à dos trop grand",
        caractere = "Téméraire, bavarde, collectionne les cailloux",
        univers = "Aventure",
        style_graphique = "BD européenne",
        proches = listOf("Son petit frère Malo", "sa mamie Rose"),
        gouts_enfant = "Chasses au trésor, nature, minéraux",
        valeurs_parent = "Partage et protection de la nature"
    )
)

private val DEFAULT_LOCAL_SITUATIONS = listOf(
    SituationDto("leo_ch4", "leo", 4, "Option 1 : Descendre par la trappe.", "Trop dur"),
    SituationDto("ines_ch7", "ines", 7, "Idée libre : on demande au robot du vaisseau", "Parfait"),
    SituationDto("sacha_ch2", "sacha", 2, "Option 2 : Ouvrir le rouleau avec Zoé.", "Trop facile"),
    SituationDto("nina_ch1", "nina", 1, "", "")
)

private val LOCAL_LEO_TIMESTAMPS = listOf(
    TimestampSegmentDto(0, "PARENT", "Au petit matin, le jeune chevalier Léo ajuste son armure en bois devant la grande tour du château. Le chat Moustache gratte doucement la pierre grise.", 0L, 11401L),
    TimestampSegmentDto(1, "ENFANT", "Regarde Tom ! La porte de la tour est entrouverte !", 11901L, 17520L),
    TimestampSegmentDto(2, "PARENT", "Son écuyer Tom s'approche sur la pointe des pieds. Sur le sol, une plume dorée brille près d'une trappe secrète.", 18020L, 27389L),
    TimestampSegmentDto(3, "ENFANT", "C'est un indice de la couronne disparue ! On descend ensemble ?", 27889L, 33801L)
)

private val LOCAL_INES_TIMESTAMPS = listOf(
    TimestampSegmentDto(0, "PARENT", "La capitaine Inès pose son vaisseau sur une planète couverte de sable violet. Sa grande sœur Lina vérifie les écrans de contrôle.", 0L, 10382L),
    TimestampSegmentDto(1, "ENFANT", "Regarde Lina ! C'est le vieux vaisseau de Papi Jo là-bas !", 10882L, 16285L),
    TimestampSegmentDto(2, "PARENT", "La porte du vaisseau est ouverte et la cabine est vide. Sur le tableau de bord clignote un message à moitié effacé.", 16785L, 26060L),
    TimestampSegmentDto(3, "ENFANT", "Pas question de perdre ! On suit les traces ou on répare la radio ?", 26560L, 32678L)
)

private val LOCAL_SACHA_TIMESTAMPS = listOf(
    TimestampSegmentDto(0, "PARENT", "La nuit tombe sur le dojo silencieux. Le jeune ninja Sacha serre contre lui le rouleau secret que son maître vient de lui confier.", 0L, 10146L),
    TimestampSegmentDto(1, "ENFANT", "Chut Biscuit ! Tu as entendu un bruit sur le toit ?", 10646L, 15975L),
    TimestampSegmentDto(2, "PARENT", "Une ombre bondit près de la fenêtre ! Biscuit aboie si fort que le voleur s'enfuit dans les bambous.", 16475L, 24521L),
    TimestampSegmentDto(3, "ENFANT", "Ouf ! On suit sa piste avec Biscuit ou on ouvre le rouleau avec Zoé ?", 25021L, 31264L)
)

private val LOCAL_NINA_TIMESTAMPS = listOf(
    TimestampSegmentDto(0, "PARENT", "Nina ajuste son bandana bleu et son sac à dos rempli de cailloux brillants. Son petit frère Malo court déjà sur le sentier de la forêt.", 0L, 10558L),
    TimestampSegmentDto(1, "ENFANT", "Attends-moi Malo ! Mamie Rose a dit que la carte commence près du grand chêne !", 11058L, 17714L),
    TimestampSegmentDto(2, "PARENT", "Sous les racines du vieux chêne, Nina repère une boîte en fer rouillée. À l'intérieur, une boussole indique un chemin caché.", 18214L, 28046L),
    TimestampSegmentDto(3, "ENFANT", "Trop chouette ! Tu es prêt pour l'aventure, Malo ?", 28546L, 34064L)
)

val DEMO_FAMILIES = listOf(
    DemoFamilyPreset(
        id = "leo",
        label = "Léo · CP",
        familyName = "Famille de Léo",
        situationId = "leo_ch4",
        universe = UniverseTheme.MEDIEVAL,
        rawResId = R.raw.episode_1,
        durationMs = 33801L,
        badge = "Chapitre 1 · Léo",
        title = "Le mystère de la couronne disparue",
        hook = "« Regarde Tom ! La porte de la tour est entrouverte ! »",
        timestamps = LOCAL_LEO_TIMESTAMPS
    ),
    DemoFamilyPreset(
        id = "ines",
        label = "Inès · CE1",
        familyName = "Famille d'Inès",
        situationId = "ines_ch7",
        universe = UniverseTheme.SPACE,
        rawResId = R.raw.episode_ines,
        durationMs = 32678L,
        badge = "Chapitre 1 · Inès",
        title = "Le signal de la planète violette",
        hook = "« Regarde Lina ! C'est le vieux vaisseau de Papi Jo là-bas ! »",
        timestamps = LOCAL_INES_TIMESTAMPS
    ),
    DemoFamilyPreset(
        id = "sacha",
        label = "Sacha · CE1",
        familyName = "Famille de Sacha",
        situationId = "sacha_ch2",
        universe = UniverseTheme.NINJA,
        rawResId = R.raw.episode_sacha,
        durationMs = 31264L,
        badge = "Chapitre 1 · Sacha",
        title = "Le secret du rouleau du dojo",
        hook = "« Chut Biscuit ! Tu as entendu un bruit sur le toit ? »",
        timestamps = LOCAL_SACHA_TIMESTAMPS
    ),
    DemoFamilyPreset(
        id = "nina",
        label = "Nina · CM1",
        familyName = "Famille de Nina",
        situationId = "nina_ch1",
        universe = UniverseTheme.ADVENTURE,
        rawResId = R.raw.episode_nina,
        durationMs = 34064L,
        badge = "Chapitre 1 · Nina",
        title = "La boussole du grand chêne",
        hook = "« Attends-moi Malo ! La carte commence près du grand chêne ! »",
        timestamps = LOCAL_NINA_TIMESTAMPS
    )
)

class HisoireViewModel(app: Application) : AndroidViewModel(app) {
    private val api = HisoireApi()
    private val _ui = MutableStateFlow(HisoireUiState())
    val ui: StateFlow<HisoireUiState> = _ui

    private var controller: MediaController? = null

    init {
        initMediaController()
        refreshData()
        startProgressLoop()
    }

    private fun initMediaController() {
        val ctx = getApplication<Application>()
        val token = SessionToken(ctx, ComponentName(ctx, PlaybackService::class.java))
        val future = MediaController.Builder(ctx, token).buildAsync()
        future.addListener({
            controller = future.get()
            controller?.addListener(object : Player.Listener {
                override fun onIsPlayingChanged(isPlaying: Boolean) {
                    _ui.update { it.copy(isPlaying = isPlaying) }
                }
            })
        }, ctx.mainExecutor)
    }

    private fun startProgressLoop() {
        viewModelScope.launch {
            while (true) {
                controller?.let { c ->
                    _ui.update {
                        it.copy(
                            positionMs = c.currentPosition.coerceAtLeast(0L),
                            durationMs = c.duration.coerceAtLeast(0L),
                            isPlaying = c.isPlaying
                        )
                    }
                }
                delay(200)
            }
        }
    }

    fun refreshData() {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                val data = api.fetchInitialData()
                _ui.update {
                    it.copy(
                        heroes = data.heroes,
                        situations = data.situations,
                        backoffice = data.backoffice,
                        statusMessage = "Connecté au serveur"
                    )
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Serveur hors ligne (${e.message})") }
            }
        }
    }

    fun openOnboarding() {
        _ui.update { it.copy(showOnboarding = true) }
    }

    fun closeOnboarding() {
        _ui.update { it.copy(showOnboarding = false) }
    }

    fun completeOnboarding(req: CreateHeroReq, pin: String) {
        val slug = req.prenom.trim().lowercase().replace(Regex("[^a-z0-9]+"), "_").trim('_').ifBlank { "enfant" }
        val newHero = HeroDto(
            id = slug,
            prenom = req.prenom.trim(),
            age = req.age,
            classe = req.classe.trim(),
            niveau_lecture = req.niveau_lecture.trim(),
            apparence = req.apparence.trim(),
            caractere = req.caractere.trim(),
            univers = req.univers.trim(),
            style_graphique = req.style_graphique.trim(),
            proches = req.proches,
            gouts_enfant = req.gouts_enfant.trim(),
            valeurs_parent = req.valeurs_parent.trim()
        )
        val newSitId = "${slug}_ch1"
        val newSit = SituationDto(id = newSitId, hero_id = slug, chapitre_cible = 1)
        val matchedTheme = when {
            req.univers.contains("espace", ignoreCase = true) -> UniverseTheme.SPACE
            req.univers.contains("ninja", ignoreCase = true) -> UniverseTheme.NINJA
            req.univers.contains("aventure", ignoreCase = true) -> UniverseTheme.ADVENTURE
            req.univers.contains("super", ignoreCase = true) -> UniverseTheme.SUPERHERO
            else -> UniverseTheme.MEDIEVAL
        }
        val cleanPin = if (pin.length == 4 && pin.all { it.isDigit() }) pin else _ui.value.pinCode

        _ui.update { state ->
            state.copy(
                showOnboarding = false,
                activeTab = AppTab.LECTURE,
                parentUnlocked = false,
                pinCode = cleanPin,
                heroes = listOf(newHero) + state.heroes.filterNot { it.id == slug },
                situations = listOf(newSit) + state.situations.filterNot { it.id == newSitId },
                activeFamilyId = slug,
                activeFamilyName = "Famille de ${newHero.prenom}",
                selectedSituationId = newSitId,
                universe = matchedTheme,
                chapterBadge = "Chapitre 1 · ${newHero.prenom}",
                chapterTitle = "Bienvenue dans ton aventure, ${newHero.prenom} !",
                chapterHook = "Ta première lettre dans l'univers ${newHero.univers} est en préparation.",
                statusMessage = "Premier profil créé pour ${newHero.prenom}"
            )
        }

        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                api.createHero(req)
                _ui.update { it.copy(statusMessage = "Profil de ${newHero.prenom} créé et envoyé au serveur") }
            } catch (_: Exception) {
                _ui.update { it.copy(statusMessage = "Profil de ${newHero.prenom} créé en local") }
            }
        }
    }

    fun requestTab(tab: AppTab) {
        if (tab == AppTab.LECTURE) {
            _ui.update { it.copy(activeTab = tab, parentUnlocked = false) }
        } else if (_ui.value.parentUnlocked) {
            _ui.update { it.copy(activeTab = tab) }
        } else {
            _ui.update { it.copy(showPinModal = true, pendingTab = tab) }
        }
    }

    fun dismissPinModal() {
        _ui.update { it.copy(showPinModal = false, pendingTab = null) }
    }

    fun tryPin(entered: String): Boolean {
        return if (entered == _ui.value.pinCode) {
            val target = _ui.value.pendingTab ?: AppTab.PARENT
            _ui.update {
                it.copy(parentUnlocked = true, showPinModal = false, activeTab = target, pendingTab = null)
            }
            true
        } else {
            false
        }
    }

    fun switchDemoFamily(familyId: String) {
        val preset = DEMO_FAMILIES.find { it.id == familyId } ?: return
        controller?.apply {
            stop()
            clearMediaItems()
        }
        _ui.update {
            it.copy(
                activeFamilyId = preset.id,
                activeFamilyName = preset.familyName,
                selectedSituationId = preset.situationId,
                universe = preset.universe,
                chapterBadge = preset.badge,
                chapterTitle = preset.title,
                chapterHook = preset.hook,
                previewBlocks = preset.timestamps.map { t -> VoiceBlockDto(t.voix, t.texte) },
                timestamps = preset.timestamps,
                durationMs = preset.durationMs,
                positionMs = 0L,
                isPlaying = false,
                audioEngine = "Épisode 1 local",
                feedbackReceipt = "",
                letterUrl = "",
                reviewSummary = "",
                statusMessage = "Famille active : ${preset.familyName} (${preset.label})"
            )
        }
    }

    fun selectSituation(id: String) {
        _ui.update { it.copy(selectedSituationId = id) }
    }

    fun setSpeed(speed: Float) {
        _ui.update { it.copy(speed = speed) }
        controller?.setPlaybackSpeed(speed)
    }

    fun setVoice(voice: String) {
        _ui.update { it.copy(voice = voice) }
    }

    fun setAnimation(enabled: Boolean) {
        _ui.update { it.copy(animationEnabled = enabled) }
    }

    fun setDuoMode(enabled: Boolean) {
        _ui.update { it.copy(duoMode = enabled) }
    }

    fun setSyncText(enabled: Boolean) {
        _ui.update { it.copy(syncTextEnabled = enabled) }
    }

    fun setUniverse(u: UniverseTheme) {
        _ui.update { it.copy(universe = u) }
    }

    fun setPinCode(pin: String) {
        if (pin.length == 4 && pin.all { it.isDigit() }) {
            _ui.update { it.copy(pinCode = pin) }
        }
    }

    fun setServerUrl(url: String) {
        val trimmed = url.trim().trimEnd('/')
        val clean = if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) trimmed else "http://$trimmed"
        api.baseUrl = clean
        _ui.update { it.copy(serverUrl = clean, statusMessage = "Connexion à $clean...") }
        refreshData()
    }

    fun togglePlayPause() {
        val c = controller ?: return
        if (c.mediaItemCount == 0) {
            loadLocalEpisode(autoPlay = true)
            return
        }
        if (c.isPlaying) c.pause() else c.play()
    }

    fun loadLocalEpisode(autoPlay: Boolean = true) {
        val preset = DEMO_FAMILIES.find { it.id == _ui.value.activeFamilyId } ?: DEMO_FAMILIES.first()
        val ctx = getApplication<Application>()
        val uri = "android.resource://${ctx.packageName}/${preset.rawResId}"
        val item = MediaItem.Builder()
            .setUri(uri)
            .setMediaMetadata(
                MediaMetadata.Builder()
                    .setTitle(preset.title)
                    .setArtist("Hi'soire · ${preset.badge}")
                    .build()
            )
            .build()
        _ui.update {
            it.copy(
                timestamps = preset.timestamps,
                audioEngine = "Épisode 1 local"
            )
        }
        controller?.apply {
            setMediaItem(item)
            prepare()
            setPlaybackSpeed(_ui.value.speed)
            if (autoPlay) play()
        }
    }

    fun seekTo(ms: Long) {
        controller?.seekTo(ms.coerceAtLeast(0L))
    }

    fun seekBy(deltaMs: Long) {
        val c = controller ?: return
        val target = (c.currentPosition + deltaMs).coerceIn(0L, c.duration.coerceAtLeast(0L))
        c.seekTo(target)
    }

    fun generateChapterAndAudio(
        choix: String,
        avisEnfant: String,
        avisParent: String,
        vocalText: String
    ) {
        viewModelScope.launch {
            _ui.update { it.copy(statusMessage = "Génération du chapitre et de l'audio en cours...") }
            try {
                api.baseUrl = _ui.value.serverUrl
                val res = api.generateChapter(
                    GenerateChapterReq(
                        situation_id = _ui.value.selectedSituationId,
                        choix_override = choix.ifBlank { null },
                        avis_override = avisEnfant.ifBlank { null },
                        avis_parent = avisParent.ifBlank { null },
                        vocal_enfant_texte = vocalText.ifBlank { null }
                    )
                )
                _ui.update {
                    it.copy(
                        chapterBadge = "Chapitre ${res.situation.chapitre_cible} · ${res.hero.prenom}",
                        chapterTitle = res.best_draft.titre_chapitre,
                        chapterHook = res.best_draft.accroche,
                        previewBlocks = res.best_draft.blocs,
                        reviewSummary = "Score: ${res.best_review.score_total}/100 · Coût: ${res.total_cost_eur}€",
                        letterUrl = "${api.baseUrl}${res.letter_url}"
                    )
                }
                loadAudioAndPlay(autoPlay = false)
                refreshData()
                _ui.update { it.copy(statusMessage = "Chapitre et audio prêts") }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur : ${e.message}") }
            }
        }
    }

    fun loadAudioAndPlay(autoPlay: Boolean = true) {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                val audioRes = api.generateAudio(
                    AudioReq(
                        situation_id = _ui.value.selectedSituationId,
                        voice = _ui.value.voice,
                        speed = _ui.value.speed,
                        duo_mode = _ui.value.duoMode
                    )
                )
                _ui.update {
                    it.copy(
                        timestamps = audioRes.timestamps,
                        audioEngine = audioRes.engine
                    )
                }
                val item = MediaItem.Builder()
                    .setUri("${api.baseUrl}${audioRes.audio_url}")
                    .setMediaMetadata(
                        MediaMetadata.Builder()
                            .setTitle(_ui.value.chapterTitle)
                            .setArtist("Hi'soire · ${_ui.value.chapterBadge}")
                            .build()
                    )
                    .build()

                controller?.apply {
                    setMediaItem(item)
                    prepare()
                    setPlaybackSpeed(_ui.value.speed)
                    if (autoPlay) play()
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur audio : ${e.message}") }
            }
        }
    }

    fun createHero(req: CreateHeroReq) {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                api.createHero(req)
                refreshData()
                _ui.update { it.copy(statusMessage = "Profil enfant créé") }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur création : ${e.message}") }
            }
        }
    }

    fun updateHero(heroId: String, req: CreateHeroReq) {
        val updatedLocal = HeroDto(
            id = heroId,
            prenom = req.prenom.trim(),
            age = req.age,
            classe = req.classe.trim(),
            niveau_lecture = req.niveau_lecture.trim(),
            apparence = req.apparence.trim(),
            caractere = req.caractere.trim(),
            univers = req.univers.trim(),
            style_graphique = req.style_graphique.trim(),
            proches = req.proches,
            gouts_enfant = req.gouts_enfant.trim(),
            valeurs_parent = req.valeurs_parent.trim()
        )
        val matchedTheme = when {
            req.univers.contains("espace", ignoreCase = true) -> UniverseTheme.SPACE
            req.univers.contains("ninja", ignoreCase = true) -> UniverseTheme.NINJA
            req.univers.contains("aventure", ignoreCase = true) -> UniverseTheme.ADVENTURE
            req.univers.contains("super", ignoreCase = true) -> UniverseTheme.SUPERHERO
            req.univers.contains("médiéval", ignoreCase = true) || req.univers.contains("medieval", ignoreCase = true) -> UniverseTheme.MEDIEVAL
            else -> _ui.value.universe
        }
        _ui.update { state ->
            state.copy(
                heroes = state.heroes.map { if (it.id == heroId) updatedLocal else it },
                universe = matchedTheme,
                activeFamilyName = "Famille de ${updatedLocal.prenom}",
                statusMessage = "Profil et envies de ${updatedLocal.prenom} mis à jour"
            )
        }
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                api.updateHero(heroId, req)
                _ui.update { it.copy(statusMessage = "Profil de ${updatedLocal.prenom} mis à jour et synchronisé") }
            } catch (_: Exception) {
                _ui.update { it.copy(statusMessage = "Profil de ${updatedLocal.prenom} mis à jour en local") }
            }
        }
    }

    fun uploadDrawing(bytes: ByteArray, filename: String) {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                val ok = api.uploadDrawing(_ui.value.selectedSituationId, bytes, filename)
                _ui.update {
                    it.copy(statusMessage = if (ok) "Dessin envoyé" else "Échec de l'envoi du dessin")
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur dessin : ${e.message}") }
            }
        }
    }

    fun uploadVoice(bytes: ByteArray, filename: String) {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                val ok = api.uploadVoice(_ui.value.selectedSituationId, bytes, filename)
                _ui.update {
                    it.copy(statusMessage = if (ok) "Message vocal envoyé" else "Échec de l'envoi du vocal")
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur vocal : ${e.message}") }
            }
        }
    }

    fun sendParentFeedback(
        choix: String,
        avisEnfant: String,
        avisParent: String,
        vocalText: String
    ) {
        viewModelScope.launch {
            _ui.update { it.copy(statusMessage = "Envoi des retours au module externe...") }
            try {
                api.baseUrl = _ui.value.serverUrl
                val res = api.sendParentFeedback(
                    _ui.value.selectedSituationId,
                    ParentFeedbackReq(
                        choix_enfant = choix,
                        avis_enfant = avisEnfant,
                        avis_parent = avisParent,
                        vocal_enfant_texte = vocalText
                    )
                )
                refreshData()
                _ui.update {
                    it.copy(
                        feedbackReceipt = "${res.message} (${res.received_at})",
                        statusMessage = "Retours transmis au module externe (${res.feedback_id})"
                    )
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur envoi externe : ${e.message}") }
            }
        }
    }

    fun validateBackoffice(enfant: String) {
        viewModelScope.launch {
            try {
                api.baseUrl = _ui.value.serverUrl
                val ok = api.validateBackoffice(enfant)
                if (ok) {
                    refreshData()
                    _ui.update { it.copy(statusMessage = "Chapitre de $enfant validé pour envoi") }
                } else {
                    _ui.update { it.copy(statusMessage = "Échec validation backoffice") }
                }
            } catch (e: Exception) {
                _ui.update { it.copy(statusMessage = "Erreur backoffice : ${e.message}") }
            }
        }
    }

    override fun onCleared() {
        controller?.release()
        super.onCleared()
    }
}
