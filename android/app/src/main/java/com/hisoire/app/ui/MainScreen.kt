package com.hisoire.app.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.MediaRecorder
import android.net.Uri
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.*
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.Backspace
import androidx.compose.material.icons.automirrored.rounded.MenuBook
import androidx.compose.material.icons.automirrored.rounded.Send
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.core.content.ContextCompat
import com.hisoire.app.R
import com.hisoire.app.data.CreateHeroReq
import java.io.File

private fun universeIcon(u: UniverseTheme): ImageVector = when (u) {
    UniverseTheme.MEDIEVAL -> Icons.Rounded.Shield
    UniverseTheme.SPACE -> Icons.Rounded.RocketLaunch
    UniverseTheme.NINJA -> Icons.Rounded.FlashOn
    UniverseTheme.ADVENTURE -> Icons.Rounded.Explore
    UniverseTheme.SUPERHERO -> Icons.Rounded.Bolt
}

private val SubtleBorder = BorderStroke(1.dp, Color.White.copy(alpha = 0.08f))

private fun fmtMs(ms: Long): String {
    val totalSec = (ms / 1000).coerceAtLeast(0L)
    return "${totalSec / 60}:${(totalSec % 60).toString().padStart(2, '0')}"
}

private fun statusBadgeColor(statut: String): Color = when {
    statut.contains("relire", ignoreCase = true) -> Color(0xFFF59E0B)
    statut.contains("envoyer", ignoreCase = true) -> Color(0xFF34D399)
    statut.contains("générer", ignoreCase = true) -> Color(0xFF38BDF8)
    statut.contains("relancer", ignoreCase = true) -> Color(0xFFF43F5E)
    statut.contains("Terminée", ignoreCase = true) -> Color(0xFFA78BFA)
    else -> Color(0xFF94A3B8)
}

@Composable
fun MainScreen(vm: HisoireViewModel) {
    val ui by vm.ui.collectAsState()
    val palette = paletteFor(ui.universe)
    val animatedAccent by animateColorAsState(palette.accent, tween(350), label = "accent")

    val colorScheme = darkColorScheme(
        primary = animatedAccent,
        onPrimary = palette.onAccent,
        secondary = palette.accentSoft,
        background = palette.bgBottom,
        surface = palette.card,
        surfaceVariant = palette.cardElevated,
        onBackground = palette.textPrimary,
        onSurface = palette.textPrimary,
        onSurfaceVariant = palette.textSecondary,
        outline = Color.White.copy(alpha = 0.22f)
    )

    MaterialTheme(colorScheme = colorScheme) {
        if (ui.showOnboarding) {
            OnboardingScreen(
                initialUniverse = ui.universe,
                initialPin = ui.pinCode,
                onUniversePreview = { vm.setUniverse(it) },
                onClose = { vm.closeOnboarding() },
                onComplete = { req, pin -> vm.completeOnboarding(req, pin) }
            )
            return@MaterialTheme
        }

        Scaffold(
            containerColor = Color.Transparent,
            bottomBar = {
                Column {
                    HorizontalDivider(color = Color.White.copy(alpha = 0.08f))
                    NavigationBar(containerColor = palette.bgTop, tonalElevation = 0.dp) {
                        val navColors = NavigationBarItemDefaults.colors(
                            selectedIconColor = animatedAccent,
                            selectedTextColor = animatedAccent,
                            indicatorColor = animatedAccent.copy(alpha = 0.14f),
                            unselectedIconColor = palette.textSecondary,
                            unselectedTextColor = palette.textSecondary
                        )
                        NavigationBarItem(
                            selected = ui.activeTab == AppTab.LECTURE,
                            onClick = { vm.requestTab(AppTab.LECTURE) },
                            icon = { Icon(Icons.Rounded.Headphones, contentDescription = "Lecture") },
                            label = { Text("Lecture", fontWeight = FontWeight.Medium) },
                            colors = navColors
                        )
                        NavigationBarItem(
                            selected = ui.activeTab == AppTab.PARENT,
                            onClick = { vm.requestTab(AppTab.PARENT) },
                            icon = {
                                Icon(
                                    if (ui.parentUnlocked) Icons.Rounded.SupervisorAccount else Icons.Rounded.Lock,
                                    contentDescription = "Parent"
                                )
                            },
                            label = { Text("Parent", fontWeight = FontWeight.Medium) },
                            colors = navColors
                        )
                        NavigationBarItem(
                            selected = ui.activeTab == AppTab.SETTINGS,
                            onClick = { vm.requestTab(AppTab.SETTINGS) },
                            icon = {
                                Icon(
                                    if (ui.parentUnlocked) Icons.Rounded.Settings else Icons.Rounded.Lock,
                                    contentDescription = "Paramètres"
                                )
                            },
                            label = { Text("Paramètres", fontWeight = FontWeight.Medium) },
                            colors = navColors
                        )
                    }
                }
            }
        ) { padding ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(Brush.verticalGradient(listOf(palette.bgTop, palette.bgBottom)))
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(padding)
                        .padding(horizontal = 16.dp)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 14.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Image(
                                painter = painterResource(id = R.drawable.logo_hisoire),
                                contentDescription = "Logo Hi'soire",
                                contentScale = ContentScale.Crop,
                                modifier = Modifier
                                    .size(38.dp)
                                    .clip(RoundedCornerShape(10.dp))
                            )
                            Column {
                                Text(
                                    "Hi'soire",
                                    fontSize = 20.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = palette.textPrimary,
                                    letterSpacing = (-0.4).sp
                                )
                                Text(
                                    ui.activeFamilyName,
                                    fontSize = 11.sp,
                                    color = palette.textSecondary
                                )
                            }
                        }
                        Surface(
                            color = palette.card,
                            shape = RoundedCornerShape(50),
                            border = SubtleBorder
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                Icon(
                                    universeIcon(ui.universe),
                                    contentDescription = null,
                                    tint = animatedAccent,
                                    modifier = Modifier.size(15.dp)
                                )
                                Text(
                                    ui.universe.label,
                                    color = palette.textPrimary,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold
                                )
                            }
                        }
                    }

                    when (ui.activeTab) {
                        AppTab.LECTURE -> LectureTab(ui, vm, palette)
                        AppTab.PARENT -> ParentTab(ui, vm, palette)
                        AppTab.SETTINGS -> SettingsTab(ui, vm, palette)
                    }
                }
            }
        }

        if (ui.showPinModal) {
            PinModal(
                palette = palette,
                onDismiss = { vm.dismissPinModal() },
                onSubmit = { vm.tryPin(it) }
            )
        }
    }
}

@Composable
private fun LectureTab(ui: HisoireUiState, vm: HisoireViewModel, palette: UniversePalette) {
    val progress = if (ui.durationMs > 0) (ui.positionMs.toFloat() / ui.durationMs.toFloat()).coerceIn(0f, 1f) else 0f
    val pulseTransition = rememberInfiniteTransition(label = "playPulse")
    val haloScale by pulseTransition.animateFloat(
        initialValue = 1f,
        targetValue = if (ui.isPlaying) 1.12f else 1f,
        animationSpec = infiniteRepeatable(tween(1100, easing = FastOutSlowInEasing), RepeatMode.Reverse),
        label = "haloScale"
    )

    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(18.dp),
        contentPadding = PaddingValues(bottom = 22.dp)
    ) {
        // Carte chapitre avec bannière vectorielle illustrée
        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(22.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column {
                    ChapterBannerIllustration(
                        universe = ui.universe,
                        palette = palette,
                        isPlaying = ui.isPlaying,
                        animationEnabled = ui.animationEnabled
                    )
                    Column(modifier = Modifier.padding(horizontal = 20.dp, vertical = 16.dp)) {
                        Text(
                            ui.chapterBadge.uppercase(),
                            color = palette.accent,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold,
                            letterSpacing = 1.sp
                        )
                        Spacer(Modifier.height(6.dp))
                        Text(
                            ui.chapterTitle,
                            color = palette.textPrimary,
                            fontSize = 21.sp,
                            fontWeight = FontWeight.Bold,
                            lineHeight = 27.sp
                        )
                        Spacer(Modifier.height(6.dp))
                        Text(
                            ui.chapterHook,
                            color = Color(0xFFCBD5E1),
                            fontSize = 14.sp,
                            lineHeight = 21.sp
                        )
                    }
                }
            }
        }

        // Piste de lecture vectorielle interactive et animée
        item {
            Column {
                AnimatedStoryTrack(
                    universe = ui.universe,
                    palette = palette,
                    progress = progress,
                    isPlaying = ui.isPlaying,
                    animationEnabled = ui.animationEnabled,
                    timestamps = ui.timestamps,
                    durationMs = ui.durationMs,
                    onSeekRatio = { ratio ->
                        if (ui.durationMs > 0) vm.seekTo((ratio * ui.durationMs).toLong())
                    }
                )
                Spacer(Modifier.height(8.dp))
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 6.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(fmtMs(ui.positionMs), color = palette.textSecondary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        if (ui.isPlaying) {
                            MiniAudioVisualizer(isPlaying = true, color = palette.accent)
                        }
                        Text(
                            if (ui.isPlaying) "Lecture en cours" else ui.audioEngine,
                            color = if (ui.isPlaying) palette.accentSoft else palette.textSecondary,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Medium
                        )
                    }
                    Text(fmtMs(ui.durationMs), color = palette.textSecondary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
                }
            }
        }

        // Commandes de lecture enfant avec halo pulsant
        item {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(vertical = 4.dp),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Surface(
                    color = palette.card,
                    shape = CircleShape,
                    border = SubtleBorder,
                    modifier = Modifier
                        .size(68.dp)
                        .clip(CircleShape)
                        .clickable { vm.seekBy(-10_000L) }
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Icon(Icons.Rounded.Replay10, contentDescription = "Reculer 10 secondes", tint = palette.textPrimary, modifier = Modifier.size(26.dp))
                        Text("-10 s", fontSize = 10.sp, color = palette.textSecondary)
                    }
                }

                Spacer(Modifier.width(20.dp))

                Box(contentAlignment = Alignment.Center) {
                    if (ui.isPlaying) {
                        Box(
                            modifier = Modifier
                                .width(164.dp)
                                .height(104.dp)
                                .scale(haloScale)
                                .clip(RoundedCornerShape(30.dp))
                                .background(palette.accent.copy(alpha = 0.20f))
                        )
                    }
                    Button(
                        onClick = { vm.togglePlayPause() },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = palette.accent,
                            contentColor = palette.onAccent
                        ),
                        shape = RoundedCornerShape(28.dp),
                        elevation = ButtonDefaults.buttonElevation(defaultElevation = 6.dp),
                        modifier = Modifier
                            .width(156.dp)
                            .height(98.dp)
                    ) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Icon(
                                if (ui.isPlaying) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                                contentDescription = if (ui.isPlaying) "Pause" else "Écouter",
                                modifier = Modifier.size(38.dp)
                            )
                            Text(
                                if (ui.isPlaying) "PAUSE" else "ÉCOUTER",
                                fontSize = 15.sp,
                                fontWeight = FontWeight.ExtraBold,
                                letterSpacing = 0.8.sp
                            )
                        }
                    }
                }

                Spacer(Modifier.width(20.dp))

                Surface(
                    color = palette.card,
                    shape = CircleShape,
                    border = SubtleBorder,
                    modifier = Modifier
                        .size(68.dp)
                        .clip(CircleShape)
                        .clickable { vm.seekBy(10_000L) }
                ) {
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center
                    ) {
                        Icon(Icons.Rounded.Forward10, contentDescription = "Avancer 10 secondes", tint = palette.textPrimary, modifier = Modifier.size(26.dp))
                        Text("+10 s", fontSize = 10.sp, color = palette.textSecondary)
                    }
                }
            }
        }

        // Sélecteur de vitesse segmenté
        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(50),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Row(
                    modifier = Modifier.padding(4.dp),
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    listOf(0.75f to "Lent", 0.90f to "Normal", 1.15f to "Rapide").forEach { (spd, label) ->
                        val selected = kotlin.math.abs(ui.speed - spd) < 0.05f
                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(50))
                                .background(if (selected) palette.accent.copy(alpha = 0.20f) else Color.Transparent)
                                .clickable { vm.setSpeed(spd) }
                                .padding(vertical = 10.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                label,
                                color = if (selected) palette.accent else palette.textSecondary,
                                fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                fontSize = 13.sp
                            )
                        }
                    }
                }
            }
        }

        // Paragraphes synchronisés
        if (ui.syncTextEnabled && ui.timestamps.isNotEmpty()) {
            item {
                Text(
                    "Repère texte · touchez un passage pour y sauter",
                    color = palette.accent,
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp,
                    letterSpacing = 0.4.sp
                )
            }
            items(ui.timestamps) { seg ->
                val isCurrent = ui.positionMs in seg.startMs..seg.endMs
                Surface(
                    color = if (isCurrent) palette.accent.copy(alpha = 0.16f) else palette.card,
                    shape = RoundedCornerShape(14.dp),
                    border = if (isCurrent) BorderStroke(1.dp, palette.accent.copy(alpha = 0.55f)) else SubtleBorder,
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { vm.seekTo(seg.startMs) }
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                if (seg.voix == "ENFANT") "Voix enfant" else "Narrateur",
                                color = palette.accent,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(fmtMs(seg.startMs), color = palette.textSecondary, fontSize = 11.sp)
                        }
                        Spacer(Modifier.height(4.dp))
                        Text(seg.texte, color = palette.textPrimary, fontSize = 14.sp, lineHeight = 20.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun ParentTab(ui: HisoireUiState, vm: HisoireViewModel, palette: UniversePalette) {
    val ctx = LocalContext.current
    val currentSituation = ui.situations.find { it.id == ui.selectedSituationId }
    val currentHero = ui.heroes.find { it.id == currentSituation?.hero_id }
        ?: ui.heroes.find { it.id == ui.activeFamilyId }
        ?: ui.heroes.firstOrNull()

    var heroFormMode by remember { mutableStateOf<String?>(null) }
    var prenom by remember { mutableStateOf("") }
    var ageText by remember { mutableStateOf("7") }
    var classe by remember { mutableStateOf("CE1") }
    var niveauLecture by remember { mutableStateOf("") }
    var apparence by remember { mutableStateOf("") }
    var caractere by remember { mutableStateOf("") }
    var prochesText by remember { mutableStateOf("") }
    var univers by remember { mutableStateOf("Médiéval") }
    var gouts by remember { mutableStateOf("") }
    var valeurs by remember { mutableStateOf("") }

    var choix by remember { mutableStateOf("") }
    var avisEnfant by remember { mutableStateOf("Parfait") }
    var avisParent by remember { mutableStateOf("") }
    var vocalText by remember { mutableStateOf("") }

    fun openEditHero(hero: com.hisoire.app.data.HeroDto) {
        prenom = hero.prenom
        ageText = hero.age.toString()
        classe = hero.classe
        niveauLecture = hero.niveau_lecture
        apparence = hero.apparence
        caractere = hero.caractere
        prochesText = hero.proches.joinToString(", ")
        univers = hero.univers
        gouts = hero.gouts_enfant
        valeurs = hero.valeurs_parent
        heroFormMode = "edit"
    }

    fun openCreateHero() {
        prenom = ""
        ageText = "7"
        classe = "CE1"
        niveauLecture = "Lit des phrases courtes"
        apparence = ""
        caractere = ""
        prochesText = ""
        univers = "Médiéval"
        gouts = ""
        valeurs = ""
        heroFormMode = "create"
    }

    var isRecording by remember { mutableStateOf(false) }
    var recorder by remember { mutableStateOf<MediaRecorder?>(null) }
    var audioFile by remember { mutableStateOf<File?>(null) }

    fun startRecording() {
        val outFile = File(ctx.cacheDir, "vocal_${System.currentTimeMillis()}.m4a")
        val mr = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            MediaRecorder(ctx)
        } else {
            @Suppress("DEPRECATION")
            MediaRecorder()
        }
        try {
            mr.setAudioSource(MediaRecorder.AudioSource.MIC)
            mr.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
            mr.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
            mr.setAudioSamplingRate(16000)
            mr.setOutputFile(outFile.absolutePath)
            mr.prepare()
            mr.start()
            recorder = mr
            audioFile = outFile
            isRecording = true
        } catch (_: Exception) {
            runCatching { mr.release() }
            isRecording = false
        }
    }

    fun stopAndUploadRecording() {
        try {
            recorder?.stop()
        } catch (_: Exception) {
        } finally {
            runCatching { recorder?.release() }
            recorder = null
            isRecording = false
        }
        audioFile?.takeIf { it.exists() && it.length() > 0 }?.let { file ->
            vm.uploadVoice(file.readBytes(), file.name)
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            runCatching { recorder?.release() }
            recorder = null
        }
    }

    val micPermissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) startRecording()
    }

    val imagePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        uri?.let {
            ctx.contentResolver.openInputStream(it)?.use { stream ->
                vm.uploadDrawing(stream.readBytes(), "dessin.jpg")
            }
        }
    }

    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(14.dp),
        contentPadding = PaddingValues(bottom = 22.dp)
    ) {
        // Carte dédiée : Profil de l'enfant et ses envies
        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(20.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Profil de l'enfant et envies", color = palette.textPrimary, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                            if (currentHero != null) {
                                Text(
                                    "${currentHero.prenom} · ${currentHero.age} ans (${currentHero.classe}) · ${currentHero.univers}",
                                    color = palette.accentSoft,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Medium
                                )
                            }
                        }
                        TextButton(onClick = { if (heroFormMode == "create") heroFormMode = null else openCreateHero() }) {
                            Icon(Icons.Rounded.Add, contentDescription = null, tint = palette.accent, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(4.dp))
                            Text("Nouveau", color = palette.accent, fontWeight = FontWeight.SemiBold)
                        }
                    }

                    if (currentHero != null && heroFormMode == null) {
                        Surface(
                            color = palette.cardElevated.copy(alpha = 0.7f),
                            shape = RoundedCornerShape(14.dp),
                            border = SubtleBorder,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(
                                    "Envies : ${currentHero.gouts_enfant.ifBlank { "Non renseignées" }}",
                                    color = palette.textPrimary,
                                    fontSize = 13.sp
                                )
                                Text(
                                    "Valeurs : ${currentHero.valeurs_parent.ifBlank { "Non renseignées" }}",
                                    color = palette.textSecondary,
                                    fontSize = 12.sp
                                )
                                Text(
                                    "Niveau : ${currentHero.niveau_lecture}",
                                    color = palette.textSecondary,
                                    fontSize = 12.sp
                                )
                            }
                        }
                        OutlinedButton(
                            onClick = { openEditHero(currentHero) },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(14.dp)
                        ) {
                            Icon(Icons.Rounded.Edit, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text("Modifier le profil et les envies de ${currentHero.prenom}", fontWeight = FontWeight.SemiBold)
                        }
                    }

                    if (heroFormMode != null) {
                        val isEdit = heroFormMode == "edit" && currentHero != null
                        Text(
                            if (isEdit) "Mettre à jour ${currentHero!!.prenom} et ses envies" else "Créer un nouveau profil enfant",
                            color = palette.accent,
                            fontWeight = FontWeight.SemiBold,
                            fontSize = 13.sp
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedTextField(
                                value = prenom,
                                onValueChange = { prenom = it },
                                label = { Text("Prénom") },
                                modifier = Modifier.weight(1.4f)
                            )
                            OutlinedTextField(
                                value = ageText,
                                onValueChange = { ageText = it.filter { ch -> ch.isDigit() }.take(2) },
                                label = { Text("Âge") },
                                modifier = Modifier.weight(0.7f)
                            )
                            OutlinedTextField(
                                value = classe,
                                onValueChange = { classe = it },
                                label = { Text("Classe") },
                                modifier = Modifier.weight(0.9f)
                            )
                        }

                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("Univers préféré", color = palette.textSecondary, fontSize = 12.sp)
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                UniverseTheme.entries.forEach { u ->
                                    FilterChip(
                                        selected = univers.equals(u.label, ignoreCase = true),
                                        onClick = { univers = u.label },
                                        label = { Text(u.label, fontSize = 12.sp) }
                                    )
                                }
                            }
                        }

                        OutlinedTextField(
                            value = gouts,
                            onValueChange = { gouts = it },
                            label = { Text("Envies et passions de l'enfant (thèmes, héros, animaux...)") },
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = valeurs,
                            onValueChange = { valeurs = it },
                            label = { Text("Valeurs parentales à transmettre") },
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = niveauLecture,
                            onValueChange = { niveauLecture = it },
                            label = { Text("Niveau de lecture") },
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = apparence,
                            onValueChange = { apparence = it },
                            label = { Text("Apparence du héros") },
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = caractere,
                            onValueChange = { caractere = it },
                            label = { Text("Caractère") },
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = prochesText,
                            onValueChange = { prochesText = it },
                            label = { Text("Proches à intégrer (séparés par virgules)") },
                            modifier = Modifier.fillMaxWidth()
                        )

                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            OutlinedButton(
                                onClick = { heroFormMode = null },
                                modifier = Modifier.weight(1f),
                                shape = RoundedCornerShape(14.dp)
                            ) { Text("Annuler") }
                            Button(
                                onClick = {
                                    if (prenom.isNotBlank()) {
                                        val prochesList = prochesText.split(",").map { it.trim() }.filter { it.isNotEmpty() }
                                        val parsedAge = ageText.toIntOrNull()?.coerceIn(4, 15) ?: (if (isEdit) currentHero!!.age else 7)
                                        val req = CreateHeroReq(
                                            prenom = prenom,
                                            age = parsedAge,
                                            classe = classe.ifBlank { "CE1" },
                                            univers = univers.ifBlank { "Médiéval" },
                                            style_graphique = if (isEdit) currentHero!!.style_graphique else "BD européenne",
                                            niveau_lecture = niveauLecture.ifBlank { "Phrases courtes" },
                                            apparence = apparence.ifBlank { "Cheveux bouclés" },
                                            caractere = caractere.ifBlank { "Curieux" },
                                            proches = prochesList.ifEmpty { if (isEdit) currentHero!!.proches else listOf("Maman", "Chat") },
                                            gouts_enfant = gouts,
                                            valeurs_parent = valeurs
                                        )
                                        if (isEdit) vm.updateHero(currentHero!!.id, req) else vm.createHero(req)
                                        heroFormMode = null
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = palette.onAccent),
                                modifier = Modifier.weight(1.4f),
                                shape = RoundedCornerShape(14.dp)
                            ) {
                                Text(if (isEdit) "Enregistrer" else "Créer", fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        }

        // Carte retours hebdomadaires & envoi module externe
        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(20.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("Droit de regard et retours de la semaine", color = palette.textPrimary, fontSize = 17.sp, fontWeight = FontWeight.Bold)

                    Surface(
                        color = palette.accent.copy(alpha = 0.12f),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Icon(Icons.Rounded.Schedule, contentDescription = null, tint = palette.accentSoft, modifier = Modifier.size(16.dp))
                            Text(
                                "Deadline retour : Mercredi 18h00 (suite automatique sinon)",
                                color = palette.accentSoft,
                                fontSize = 12.sp
                            )
                        }
                    }

                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        ui.situations.take(4).forEach { sit ->
                            FilterChip(
                                selected = sit.id == ui.selectedSituationId,
                                onClick = { vm.selectSituation(sit.id) },
                                label = { Text(sit.id, fontSize = 12.sp) }
                            )
                        }
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        OutlinedTextField(
                            value = vocalText,
                            onValueChange = { vocalText = it },
                            label = { Text(if (isRecording) "Enregistrement micro en cours..." else "Résumé vocal de l'enfant") },
                            modifier = Modifier.weight(1f)
                        )
                        Button(
                            onClick = {
                                if (isRecording) {
                                    stopAndUploadRecording()
                                } else {
                                    val granted = ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                                    if (granted) startRecording() else micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                                }
                            },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = if (isRecording) Color(0xFFEF4444) else palette.accent,
                                contentColor = if (isRecording) Color.White else palette.onAccent
                            ),
                            shape = RoundedCornerShape(12.dp),
                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 15.dp)
                        ) {
                            Icon(
                                if (isRecording) Icons.Rounded.Stop else Icons.Rounded.Mic,
                                contentDescription = if (isRecording) "Arrêter" else "Enregistrer"
                            )
                        }
                    }

                    OutlinedTextField(value = choix, onValueChange = { choix = it }, label = { Text("Choix de la suite / idée libre") }, modifier = Modifier.fillMaxWidth())

                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("Niveau ressenti par l'enfant", color = palette.textSecondary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            listOf("Trop facile", "Parfait", "Trop dur").forEach { option ->
                                FilterChip(
                                    selected = avisEnfant == option,
                                    onClick = { avisEnfant = option },
                                    label = { Text(option, fontSize = 12.sp) }
                                )
                            }
                        }
                    }

                    OutlinedTextField(value = avisParent, onValueChange = { avisParent = it }, label = { Text("Avis du parent (valeurs, rythme)") }, modifier = Modifier.fillMaxWidth())

                    OutlinedButton(onClick = { imagePicker.launch("image/*") }, modifier = Modifier.fillMaxWidth()) {
                        Icon(Icons.Rounded.Image, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Déposer la photo du dessin")
                    }

                    Button(
                        onClick = { vm.sendParentFeedback(choix, avisEnfant, avisParent, vocalText) },
                        colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = palette.onAccent),
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp)
                    ) {
                        Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Envoyer les retours au module externe", fontWeight = FontWeight.Bold)
                    }

                    OutlinedButton(
                        onClick = { vm.generateChapterAndAudio(choix, avisEnfant, avisParent, vocalText) },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp)
                    ) {
                        Icon(Icons.Rounded.AutoAwesome, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Générer chapitre et audio (serveur)", fontWeight = FontWeight.SemiBold)
                    }

                    if (ui.feedbackReceipt.isNotBlank()) {
                        Surface(
                            color = Color(0xFF34D399).copy(alpha = 0.14f),
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(
                                ui.feedbackReceipt,
                                color = Color(0xFF6EE7B7),
                                fontWeight = FontWeight.SemiBold,
                                fontSize = 12.sp,
                                modifier = Modifier.padding(10.dp)
                            )
                        }
                    }
                    if (ui.statusMessage.isNotBlank()) {
                        Text(ui.statusMessage, color = palette.textSecondary, fontSize = 12.sp)
                    }
                    if (ui.reviewSummary.isNotBlank()) {
                        Text(ui.reviewSummary, color = palette.accent, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    }
                    if (ui.letterUrl.isNotBlank()) {
                        OutlinedButton(
                            onClick = { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(ui.letterUrl))) },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(Icons.Rounded.Print, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text("Ouvrir la lettre A4 imprimable")
                        }
                    }
                }
            }
        }

        if (ui.backoffice.isNotEmpty()) {
            item {
                Surface(
                    color = palette.card,
                    shape = RoundedCornerShape(20.dp),
                    border = SubtleBorder,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Icon(Icons.Rounded.ListAlt, contentDescription = null, tint = palette.accent, modifier = Modifier.size(20.dp))
                            Text("Backoffice histoires (${ui.backoffice.size})", color = palette.textPrimary, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                        }
                        ui.backoffice.forEach { row ->
                            val badgeColor = statusBadgeColor(row.statut)
                            Surface(
                                color = palette.cardElevated.copy(alpha = 0.7f),
                                shape = RoundedCornerShape(14.dp),
                                border = SubtleBorder,
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Row(
                                    modifier = Modifier
                                        .padding(12.dp)
                                        .fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        Text("${row.enfant} · ${row.univers} (${row.chapitre})", color = palette.textPrimary, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            Surface(
                                                color = badgeColor.copy(alpha = 0.16f),
                                                shape = RoundedCornerShape(50)
                                            ) {
                                                Text(
                                                    row.statut,
                                                    color = badgeColor,
                                                    fontSize = 11.sp,
                                                    fontWeight = FontWeight.SemiBold,
                                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp)
                                                )
                                            }
                                            if (row.attente.isNotBlank()) {
                                                Text("Attente : ${row.attente}", color = palette.textSecondary, fontSize = 11.sp)
                                            }
                                        }
                                    }
                                    if (row.statut == "Lettre à relire") {
                                        Button(
                                            onClick = { vm.validateBackoffice(row.enfant) },
                                            colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = palette.onAccent),
                                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)
                                        ) {
                                            Icon(Icons.Rounded.Check, contentDescription = null, modifier = Modifier.size(16.dp))
                                            Spacer(Modifier.width(4.dp))
                                            Text("Valider", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SettingsTab(ui: HisoireUiState, vm: HisoireViewModel, palette: UniversePalette) {
    var urlInput by remember(ui.serverUrl) { mutableStateOf(ui.serverUrl) }
    var pinInput by remember { mutableStateOf("") }

    LazyColumn(
        verticalArrangement = Arrangement.spacedBy(14.dp),
        contentPadding = PaddingValues(bottom = 22.dp)
    ) {
        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(20.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Icon(Icons.Rounded.SwapHoriz, contentDescription = null, tint = palette.accent, modifier = Modifier.size(20.dp))
                        Text("Mode Démo · Changer de famille", color = palette.textPrimary, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                    }
                    Text(
                        "Bascule instantanément l'épisode, l'univers et le profil actif parmi les 4 familles d'entraînement :",
                        color = palette.textSecondary, fontSize = 12.sp
                    )
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        DEMO_FAMILIES.forEach { fam ->
                            val famColor = paletteFor(fam.universe).accent
                            FilterChip(
                                selected = ui.activeFamilyId == fam.id,
                                onClick = { vm.switchDemoFamily(fam.id) },
                                leadingIcon = {
                                    Box(
                                        modifier = Modifier
                                            .size(8.dp)
                                            .clip(CircleShape)
                                            .background(famColor)
                                    )
                                },
                                label = { Text(fam.label, fontSize = 13.sp, fontWeight = FontWeight.SemiBold) }
                            )
                        }
                    }
                    Text("Famille active : ${ui.activeFamilyName}", color = palette.accentSoft, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                    HorizontalDivider(color = Color.White.copy(alpha = 0.08f))
                    OutlinedButton(
                        onClick = { vm.openOnboarding() },
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(14.dp)
                    ) {
                        Icon(Icons.Rounded.PersonAdd, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Simuler la première ouverture (création de profil)", fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                    }
                }
            }
        }

        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(20.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("Réglages audio et univers", color = palette.textPrimary, fontSize = 18.sp, fontWeight = FontWeight.Bold)

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Voix", color = palette.textPrimary)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            listOf("Fr_female" to "Claire", "Fr_male" to "Tom").forEach { (v, label) ->
                                FilterChip(selected = ui.voice == v, onClick = { vm.setVoice(v) }, label = { Text(label) })
                            }
                        }
                    }

                    Text("Vitesse : ${"%.2f".format(ui.speed)}x", color = palette.textPrimary)
                    Slider(value = ui.speed, onValueChange = { vm.setSpeed(it) }, valueRange = 0.70f..1.30f)

                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("Animation sur la piste de lecture", color = palette.textPrimary)
                        Switch(checked = ui.animationEnabled, onCheckedChange = { vm.setAnimation(it) })
                    }
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("Mode Duo Papier", color = palette.textPrimary)
                        Switch(checked = ui.duoMode, onCheckedChange = { vm.setDuoMode(it) })
                    }
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("Repère texte synchronisé", color = palette.textPrimary)
                        Switch(checked = ui.syncTextEnabled, onCheckedChange = { vm.setSyncText(it) })
                    }

                    Text("Univers de l'application", color = palette.textPrimary, fontWeight = FontWeight.SemiBold)
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        UniverseTheme.entries.forEach { u ->
                            FilterChip(
                                selected = ui.universe == u,
                                onClick = { vm.setUniverse(u) },
                                leadingIcon = {
                                    Icon(
                                        universeIcon(u),
                                        contentDescription = null,
                                        modifier = Modifier.size(16.dp)
                                    )
                                },
                                label = { Text(u.label, fontSize = 13.sp) }
                            )
                        }
                    }

                    OutlinedTextField(
                        value = pinInput,
                        onValueChange = { v ->
                            val clean = v.filter { it.isDigit() }.take(4)
                            pinInput = clean
                            if (clean.length == 4) { vm.setPinCode(clean); pinInput = "" }
                        },
                        label = { Text("Changer le code PIN (actuel : ${ui.pinCode})") },
                        modifier = Modifier.fillMaxWidth()
                    )

                    OutlinedTextField(
                        value = urlInput,
                        onValueChange = { urlInput = it },
                        label = { Text("URL du serveur collègue (ex. 192.168.1.42:8000)") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Button(
                        onClick = { vm.setServerUrl(urlInput) },
                        colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = palette.onAccent),
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Connecter au PC du collègue", fontWeight = FontWeight.Bold)
                    }
                    if (ui.statusMessage.isNotBlank()) {
                        Text(
                            ui.statusMessage,
                            color = if (ui.statusMessage.contains("Connecté")) Color(0xFF6EE7B7) else palette.textSecondary,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Medium
                        )
                    }
                }
            }
        }

        item {
            Surface(
                color = palette.card,
                shape = RoundedCornerShape(20.dp),
                border = SubtleBorder,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Icon(Icons.Rounded.CreditCard, contentDescription = null, tint = palette.accent, modifier = Modifier.size(18.dp))
                        Text("Mon compte et abonnement", color = palette.textPrimary, fontWeight = FontWeight.Bold)
                    }
                    Text("Titulaire : ${ui.activeFamilyName}", color = palette.textPrimary, fontSize = 13.sp)
                    Text("Formule : Saison 3 mois · 1 lettre / semaine", color = palette.textSecondary, fontSize = 13.sp)
                    Text("Paiement : Visa •••• 4242 (Actif)", color = palette.textSecondary, fontSize = 13.sp)
                }
            }
        }
    }
}

@Composable
private fun PinModal(palette: UniversePalette, onDismiss: () -> Unit, onSubmit: (String) -> Boolean) {
    var buffer by remember { mutableStateOf("") }
    var error by remember { mutableStateOf(false) }

    Dialog(onDismissRequest = onDismiss) {
        Surface(
            color = palette.card,
            shape = RoundedCornerShape(24.dp),
            border = SubtleBorder
        ) {
            Column(modifier = Modifier.padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Box(
                    modifier = Modifier
                        .size(48.dp)
                        .clip(CircleShape)
                        .background(palette.accent.copy(alpha = 0.16f)),
                    contentAlignment = Alignment.Center
                ) {
                    Icon(Icons.Rounded.Lock, contentDescription = null, tint = palette.accent, modifier = Modifier.size(24.dp))
                }
                Spacer(Modifier.height(10.dp))
                Text("Espace réservé aux parents", color = palette.textPrimary, fontWeight = FontWeight.Bold, fontSize = 17.sp)
                Spacer(Modifier.height(4.dp))
                Text("Code PIN (défaut : 1212)", color = palette.textSecondary, fontSize = 12.sp)
                Spacer(Modifier.height(14.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    for (i in 0 until 4) {
                        Box(
                            modifier = Modifier
                                .size(14.dp)
                                .clip(CircleShape)
                                .background(if (i < buffer.length) palette.accent else Color.White.copy(alpha = 0.2f))
                        )
                    }
                }
                if (error) {
                    Spacer(Modifier.height(6.dp))
                    Text("Code incorrect", color = Color(0xFFFCA5A5), fontSize = 12.sp)
                }
                Spacer(Modifier.height(16.dp))

                val rows = listOf(
                    listOf("1", "2", "3"),
                    listOf("4", "5", "6"),
                    listOf("7", "8", "9"),
                    listOf("BACK", "0", "CLOSE")
                )
                rows.forEach { row ->
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.padding(vertical = 4.dp)) {
                        row.forEach { key ->
                            Button(
                                onClick = {
                                    error = false
                                    when (key) {
                                        "CLOSE" -> onDismiss()
                                        "BACK" -> buffer = buffer.dropLast(1)
                                        else -> if (buffer.length < 4) {
                                            buffer += key
                                            if (buffer.length == 4) {
                                                if (!onSubmit(buffer)) {
                                                    error = true
                                                    buffer = ""
                                                }
                                            }
                                        }
                                    }
                                },
                                shape = CircleShape,
                                contentPadding = PaddingValues(0.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = palette.cardElevated),
                                modifier = Modifier.size(62.dp)
                            ) {
                                when (key) {
                                    "BACK" -> Icon(Icons.AutoMirrored.Rounded.Backspace, contentDescription = "Effacer", tint = palette.textPrimary)
                                    "CLOSE" -> Icon(Icons.Rounded.Close, contentDescription = "Fermer", tint = palette.textPrimary)
                                    else -> Text(key, fontSize = 20.sp, color = palette.textPrimary, fontWeight = FontWeight.SemiBold)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OnboardingScreen(
    initialUniverse: UniverseTheme,
    initialPin: String,
    onUniversePreview: (UniverseTheme) -> Unit,
    onClose: () -> Unit,
    onComplete: (CreateHeroReq, String) -> Unit
) {
    var step by remember { mutableIntStateOf(1) }
    var selectedUniverse by remember { mutableStateOf(initialUniverse) }
    val palette = paletteFor(selectedUniverse)

    var prenom by remember { mutableStateOf("") }
    var ageText by remember { mutableStateOf("7") }
    var classe by remember { mutableStateOf("CE1") }
    var niveauLecture by remember { mutableStateOf("Lit des phrases courtes, lentement") }
    var apparence by remember { mutableStateOf("") }
    var caractere by remember { mutableStateOf("") }
    var prochesText by remember { mutableStateOf("") }
    var gouts by remember { mutableStateOf("") }
    var valeurs by remember { mutableStateOf("") }
    var pinCode by remember { mutableStateOf(initialPin) }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Brush.verticalGradient(listOf(palette.bgTop, palette.bgBottom)))
            .systemBarsPadding()
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
            contentPadding = PaddingValues(top = 12.dp, bottom = 28.dp)
        ) {
            // Barre supérieure avec bouton Fermer
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        "Étape $step sur 3",
                        color = palette.accentSoft,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 0.6.sp
                    )
                    IconButton(onClick = onClose) {
                        Icon(Icons.Rounded.Close, contentDescription = "Fermer", tint = palette.textSecondary)
                    }
                }
            }

            // En-tête de bienvenue avec logo Hi'soire
            item {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Surface(
                        shape = RoundedCornerShape(22.dp),
                        border = BorderStroke(1.5.dp, palette.accent.copy(alpha = 0.55f)),
                        color = palette.card
                    ) {
                        Image(
                            painter = painterResource(id = R.drawable.logo_hisoire),
                            contentDescription = "Logo Hi'soire",
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.size(78.dp)
                        )
                    }
                    Spacer(Modifier.height(14.dp))
                    Text(
                        "Bienvenue dans Hi'soire",
                        color = palette.textPrimary,
                        fontSize = 24.sp,
                        fontWeight = FontWeight.Bold
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Créez le profil de votre enfant pour préparer sa première lettre personnalisée.",
                        color = palette.textSecondary,
                        fontSize = 13.sp
                    )
                    Spacer(Modifier.height(14.dp))
                    // Indicateur de progression 3 étapes
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        for (i in 1..3) {
                            Box(
                                modifier = Modifier
                                    .weight(1f)
                                    .height(5.dp)
                                    .clip(RoundedCornerShape(50))
                                    .background(if (i <= step) palette.accent else Color.White.copy(alpha = 0.14f))
                            )
                        }
                    }
                }
            }

            // Contenu de l'étape active
            item {
                Surface(
                    color = palette.card,
                    shape = RoundedCornerShape(22.dp),
                    border = SubtleBorder,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(
                        modifier = Modifier.padding(18.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        when (step) {
                            1 -> {
                                Text("1. Qui est le héros de l'histoire ?", color = palette.textPrimary, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                                OutlinedTextField(
                                    value = prenom,
                                    onValueChange = { prenom = it },
                                    label = { Text("Prénom de l'enfant") },
                                    placeholder = { Text("Ex. Léo, Camille, Sacha...") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                OutlinedTextField(
                                    value = ageText,
                                    onValueChange = { ageText = it.filter { ch -> ch.isDigit() }.take(2) },
                                    label = { Text("Âge (6 à 12 ans)") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                Text("Classe", color = palette.textSecondary, fontSize = 12.sp)
                                Row(
                                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    listOf("CP", "CE1", "CE2", "CM1", "CM2").forEach { c ->
                                        FilterChip(
                                            selected = classe == c,
                                            onClick = { classe = c },
                                            label = { Text(c) }
                                        )
                                    }
                                }
                                Text("Niveau de lecture actuel", color = palette.textSecondary, fontSize = 12.sp)
                                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    listOf(
                                        "Déchiffre des mots simples, syllabe par syllabe",
                                        "Lit des phrases courtes, lentement",
                                        "Lit couramment, mais se décourage vite",
                                        "Lit seul des textes courts"
                                    ).forEach { lvl ->
                                        FilterChip(
                                            selected = niveauLecture == lvl,
                                            onClick = { niveauLecture = lvl },
                                            label = { Text(lvl, fontSize = 12.sp) }
                                        )
                                    }
                                }
                            }

                            2 -> {
                                Text("2. Son univers et son personnage", color = palette.textPrimary, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                                Text("Choisissez l'univers de la saison :", color = palette.textSecondary, fontSize = 12.sp)
                                Row(
                                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    UniverseTheme.entries.forEach { u ->
                                        FilterChip(
                                            selected = selectedUniverse == u,
                                            onClick = {
                                                selectedUniverse = u
                                                onUniversePreview(u)
                                            },
                                            leadingIcon = {
                                                Icon(universeIcon(u), contentDescription = null, modifier = Modifier.size(16.dp))
                                            },
                                            label = { Text(u.label, fontSize = 13.sp) }
                                        )
                                    }
                                }
                                OutlinedTextField(
                                    value = apparence,
                                    onValueChange = { apparence = it },
                                    label = { Text("Apparence du héros") },
                                    placeholder = { Text("Ex. Cheveux bouclés, lunettes rondes, pull bleu") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                OutlinedTextField(
                                    value = caractere,
                                    onValueChange = { caractere = it },
                                    label = { Text("Caractère") },
                                    placeholder = { Text("Ex. Curieux, drôle, un peu timide") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                OutlinedTextField(
                                    value = prochesText,
                                    onValueChange = { prochesText = it },
                                    label = { Text("Proches à intégrer (séparés par virgules)") },
                                    placeholder = { Text("Ex. Sa sœur Lina, son chat Moustache") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                            }

                            3 -> {
                                Text("3. Ses envies et votre espace parent", color = palette.textPrimary, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                                OutlinedTextField(
                                    value = gouts,
                                    onValueChange = { gouts = it },
                                    label = { Text("Envies et passions de l'enfant") },
                                    placeholder = { Text("Ex. Dinosaures, énigmes, cabanes secrètes...") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                OutlinedTextField(
                                    value = valeurs,
                                    onValueChange = { valeurs = it },
                                    label = { Text("Valeurs parentales à transmettre") },
                                    placeholder = { Text("Ex. Entraide, courage, confiance en soi") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                                OutlinedTextField(
                                    value = pinCode,
                                    onValueChange = { pinCode = it.filter { ch -> ch.isDigit() }.take(4) },
                                    label = { Text("Code PIN parent (4 chiffres)") },
                                    modifier = Modifier.fillMaxWidth()
                                )
                            }
                        }
                    }
                }
            }

            // Boutons Précédent / Suivant / Terminer
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    if (step > 1) {
                        OutlinedButton(
                            onClick = { step -= 1 },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(14.dp)
                        ) { Text("Retour") }
                    }
                    Button(
                        onClick = {
                            if (step < 3) {
                                step += 1
                            } else {
                                val finalPrenom = prenom.trim().ifBlank { "Camille" }
                                val prochesList = prochesText.split(",").map { it.trim() }.filter { it.isNotEmpty() }
                                val styleGraphique = when (selectedUniverse) {
                                    UniverseTheme.SPACE, UniverseTheme.SUPERHERO -> "Comic US"
                                    UniverseTheme.NINJA -> "Manga"
                                    else -> "BD européenne"
                                }
                                onComplete(
                                    CreateHeroReq(
                                        prenom = finalPrenom,
                                        age = ageText.toIntOrNull()?.coerceIn(4, 15) ?: 7,
                                        classe = classe,
                                        univers = selectedUniverse.label,
                                        style_graphique = styleGraphique,
                                        niveau_lecture = niveauLecture,
                                        apparence = apparence.ifBlank { "Cheveux châtains, sourire malicieux" },
                                        caractere = caractere.ifBlank { "Curieux et courageux" },
                                        proches = prochesList.ifEmpty { listOf("Maman", "Papa") },
                                        gouts_enfant = gouts.ifBlank { "Aventures et mystères" },
                                        valeurs_parent = valeurs.ifBlank { "Entraide et confiance en soi" }
                                    ),
                                    pinCode
                                )
                            }
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = palette.accent, contentColor = palette.onAccent),
                        modifier = Modifier.weight(1.6f),
                        shape = RoundedCornerShape(14.dp)
                    ) {
                        Text(
                            if (step < 3) "Continuer" else "Créer le profil et démarrer",
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }
        }
    }
}
