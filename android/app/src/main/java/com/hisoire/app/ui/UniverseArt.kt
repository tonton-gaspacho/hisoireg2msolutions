package com.hisoire.app.ui

import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import com.hisoire.app.data.TimestampSegmentDto
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

data class UniversePalette(
    val bgTop: Color,
    val bgBottom: Color,
    val card: Color,
    val cardElevated: Color,
    val accent: Color,
    val accentSoft: Color,
    val onAccent: Color,
    val textPrimary: Color = Color(0xFFF8FAFC),
    val textSecondary: Color = Color(0xFF94A3B8)
)

fun paletteFor(u: UniverseTheme): UniversePalette = when (u) {
    UniverseTheme.MEDIEVAL -> UniversePalette(
        bgTop = Color(0xFF171B26),
        bgBottom = Color(0xFF0F131C),
        card = Color(0xFF212737),
        cardElevated = Color(0xFF2A3246),
        accent = Color(0xFFF59E0B),
        accentSoft = Color(0xFFFDE68A),
        onAccent = Color(0xFF1A1204)
    )
    UniverseTheme.SPACE -> UniversePalette(
        bgTop = Color(0xFF0A1026),
        bgBottom = Color(0xFF050814),
        card = Color(0xFF131D3B),
        cardElevated = Color(0xFF1B2850),
        accent = Color(0xFF38BDF8),
        accentSoft = Color(0xFFBAE6FD),
        onAccent = Color(0xFF041421)
    )
    UniverseTheme.NINJA -> UniversePalette(
        bgTop = Color(0xFF1A151B),
        bgBottom = Color(0xFF0E0C10),
        card = Color(0xFF251E27),
        cardElevated = Color(0xFF312834),
        accent = Color(0xFFF43F5E),
        accentSoft = Color(0xFFFECDD3),
        onAccent = Color(0xFFFFFFFF)
    )
    UniverseTheme.ADVENTURE -> UniversePalette(
        bgTop = Color(0xFF0F241B),
        bgBottom = Color(0xFF091611),
        card = Color(0xFF173427),
        cardElevated = Color(0xFF1F4534),
        accent = Color(0xFF34D399),
        accentSoft = Color(0xFFA7F3D0),
        onAccent = Color(0xFF052016)
    )
    UniverseTheme.SUPERHERO -> UniversePalette(
        bgTop = Color(0xFF191033),
        bgBottom = Color(0xFF0E081F),
        card = Color(0xFF26194C),
        cardElevated = Color(0xFF322263),
        accent = Color(0xFFFACC15),
        accentSoft = Color(0xFFFEF08A),
        onAccent = Color(0xFF1C1402)
    )
}

/**
 * Illustrated editorial banner at the top of the Lecture story card.
 * Pure Jetpack Compose Canvas vector art tailored to each universe.
 */
@Composable
fun ChapterBannerIllustration(
    universe: UniverseTheme,
    palette: UniversePalette,
    isPlaying: Boolean,
    animationEnabled: Boolean,
    modifier: Modifier = Modifier
) {
    val infinite = rememberInfiniteTransition(label = "banner")
    val phase by infinite.animateFloat(
        initialValue = 0f,
        targetValue = (2 * PI).toFloat(),
        animationSpec = infiniteRepeatable(tween(4200, easing = LinearEasing)),
        label = "bannerPhase"
    )
    val t = if (animationEnabled) phase else 0f

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(92.dp)
            .clip(RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp))
    ) {
        val w = size.width
        val h = size.height

        // Sky gradient
        drawRect(
            brush = Brush.verticalGradient(
                listOf(palette.accent.copy(alpha = 0.22f), palette.card)
            )
        )

        // Subtle stars / sparkles in sky
        val starSeeds = listOf(0.10f to 0.22f, 0.24f to 0.36f, 0.38f to 0.18f, 0.56f to 0.28f, 0.72f to 0.16f, 0.88f to 0.32f)
        starSeeds.forEachIndexed { idx, (sx, sy) ->
            val twinkle = 0.35f + 0.5f * ((sin(t + idx * 1.1f) + 1f) * 0.5f)
            drawCircle(
                color = palette.accentSoft.copy(alpha = twinkle * 0.65f),
                radius = if (idx % 2 == 0) 2.2f else 1.5f,
                center = Offset(w * sx, h * sy)
            )
        }

        when (universe) {
            UniverseTheme.MEDIEVAL -> {
                // Crescent moon
                drawCircle(palette.accentSoft.copy(alpha = 0.85f), radius = 15f, center = Offset(w * 0.16f, h * 0.32f))
                drawCircle(palette.card.copy(alpha = 0.9f), radius = 13f, center = Offset(w * 0.16f + 6f, h * 0.32f - 3f))
                // Distant rolling hills
                val hill = Path().apply {
                    moveTo(0f, h)
                    lineTo(0f, h * 0.72f)
                    cubicTo(w * 0.28f, h * 0.48f, w * 0.58f, h * 0.88f, w, h * 0.60f)
                    lineTo(w, h)
                    close()
                }
                drawPath(hill, palette.bgTop.copy(alpha = 0.65f))
                // Castle silhouette on the right
                drawCastleVector(Offset(w * 0.82f, h * 0.72f), scale = 1.15f, bodyColor = palette.bgTop, windowColor = palette.accent, flagPhase = t)
            }

            UniverseTheme.SPACE -> {
                // Nebula glow
                drawCircle(
                    brush = Brush.radialGradient(
                        listOf(palette.accent.copy(alpha = 0.28f), Color.Transparent),
                        center = Offset(w * 0.75f, h * 0.45f),
                        radius = w * 0.32f
                    ),
                    radius = w * 0.32f,
                    center = Offset(w * 0.75f, h * 0.45f)
                )
                // Ringed planet
                drawRingedPlanetVector(Offset(w * 0.80f, h * 0.48f), radius = 18f, planetColor = palette.accent, ringColor = palette.accentSoft)
                // Small moon left
                drawCircle(palette.accentSoft.copy(alpha = 0.35f), radius = 8f, center = Offset(w * 0.18f, h * 0.55f))
                // Subtle orbital arc
                drawArc(
                    color = palette.accentSoft.copy(alpha = 0.22f),
                    startAngle = 195f,
                    sweepAngle = 150f,
                    useCenter = false,
                    topLeft = Offset(w * 0.08f, h * 0.25f),
                    size = Size(w * 0.84f, h * 1.1f),
                    style = Stroke(width = 1.5f, pathEffect = PathEffect.dashPathEffect(floatArrayOf(8f, 10f)))
                )
            }

            UniverseTheme.NINJA -> {
                // Red glowing moon
                drawCircle(palette.accent.copy(alpha = 0.35f), radius = 26f, center = Offset(w * 0.22f, h * 0.42f))
                drawCircle(palette.accent.copy(alpha = 0.75f), radius = 17f, center = Offset(w * 0.22f, h * 0.42f))
                // Bamboo silhouettes
                listOf(0.08f, 0.13f, 0.90f, 0.94f).forEach { bx ->
                    drawLine(
                        color = palette.bgTop.copy(alpha = 0.75f),
                        start = Offset(w * bx, h),
                        end = Offset(w * bx + sin(t) * 2f, h * 0.12f),
                        strokeWidth = 4f
                    )
                }
                // Pagoda silhouette
                drawPagodaVector(Offset(w * 0.80f, h * 0.78f), scale = 1.1f, color = palette.bgTop, accent = palette.accent)
            }

            UniverseTheme.ADVENTURE -> {
                // Sun glow
                drawCircle(palette.accentSoft.copy(alpha = 0.25f), radius = 24f, center = Offset(w * 0.18f, h * 0.34f))
                drawCircle(palette.accentSoft.copy(alpha = 0.75f), radius = 13f, center = Offset(w * 0.18f, h * 0.34f))
                // Mountain peaks
                val peaks = Path().apply {
                    moveTo(0f, h)
                    lineTo(w * 0.15f, h * 0.48f)
                    lineTo(w * 0.32f, h * 0.78f)
                    lineTo(w * 0.48f, h * 0.42f)
                    lineTo(w * 0.68f, h * 0.85f)
                    lineTo(w, h * 0.65f)
                    lineTo(w, h)
                    close()
                }
                drawPath(peaks, palette.bgTop.copy(alpha = 0.6f))
                // Island right
                drawIslandVector(Offset(w * 0.82f, h * 0.76f), scale = 1.1f, sandColor = palette.accentSoft, palmColor = palette.accent)
            }

            UniverseTheme.SUPERHERO -> {
                // Diagonal spotlight beams
                val beam = Path().apply {
                    moveTo(w * 0.18f, h)
                    lineTo(w * 0.34f, 0f)
                    lineTo(w * 0.44f, 0f)
                    lineTo(w * 0.26f, h)
                    close()
                }
                drawPath(beam, palette.accent.copy(alpha = 0.12f + if (isPlaying) 0.05f * sin(t) else 0f))
                // City skyline silhouette
                val buildings = listOf(
                    0.05f to 0.45f, 0.14f to 0.62f, 0.24f to 0.38f,
                    0.66f to 0.50f, 0.75f to 0.30f, 0.86f to 0.55f
                )
                buildings.forEach { (bx, topY) ->
                    drawRect(
                        color = palette.bgTop.copy(alpha = 0.8f),
                        topLeft = Offset(w * bx, h * topY),
                        size = Size(w * 0.085f, h * (1f - topY))
                    )
                    // Lit windows
                    drawRect(
                        color = palette.accent.copy(alpha = 0.65f),
                        topLeft = Offset(w * bx + 6f, h * topY + 8f),
                        size = Size(5f, 5f)
                    )
                    drawRect(
                        color = palette.accent.copy(alpha = 0.45f),
                        topLeft = Offset(w * bx + 15f, h * topY + 18f),
                        size = Size(5f, 5f)
                    )
                }
            }
        }
    }
}

/**
 * Interactive illustrated storybook playback track.
 * Features a smooth undulating vector path, chapter milestone nodes,
 * animated hero vehicle/emblem moving along the curve, and destination landmark.
 */
@Composable
fun AnimatedStoryTrack(
    universe: UniverseTheme,
    palette: UniversePalette,
    progress: Float,
    isPlaying: Boolean,
    animationEnabled: Boolean,
    timestamps: List<TimestampSegmentDto>,
    durationMs: Long,
    onSeekRatio: (Float) -> Unit,
    modifier: Modifier = Modifier
) {
    val clamped = progress.coerceIn(0f, 1f)
    val infinite = rememberInfiniteTransition(label = "storyTrack")
    val animPhase by infinite.animateFloat(
        initialValue = 0f,
        targetValue = (2 * PI).toFloat(),
        animationSpec = infiniteRepeatable(tween(1400, easing = LinearEasing)),
        label = "walkerPhase"
    )
    val activePhase = if (isPlaying && animationEnabled) animPhase else 0f

    var trackWidthPx by remember { mutableFloatStateOf(1f) }
    val horizontalPadDp = 32.dp

    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(156.dp)
            .clip(RoundedCornerShape(24.dp))
            .background(
                Brush.verticalGradient(
                    listOf(palette.cardElevated.copy(alpha = 0.92f), palette.card)
                )
            )
            .pointerInput(Unit) {
                detectTapGestures { offset ->
                    val pad = horizontalPadDp.toPx()
                    val usable = (size.width - pad * 2).coerceAtLeast(1f)
                    val ratio = ((offset.x - pad) / usable).coerceIn(0f, 1f)
                    onSeekRatio(ratio)
                }
            }
            .pointerInput(Unit) {
                detectHorizontalDragGestures { change, _ ->
                    change.consume()
                    val pad = horizontalPadDp.toPx()
                    val usable = (size.width - pad * 2).coerceAtLeast(1f)
                    val ratio = ((change.position.x - pad) / usable).coerceIn(0f, 1f)
                    onSeekRatio(ratio)
                }
            }
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            trackWidthPx = size.width
            val pad = horizontalPadDp.toPx()
            val startX = pad
            val endX = size.width - pad
            val usableW = (endX - startX).coerceAtLeast(1f)
            val centerY = size.height * 0.58f
            val waveAmp = size.height * 0.16f

            fun pointAt(r: Float): Offset {
                val x = startX + usableW * r
                val y = centerY - sin(r * PI * 2.0).toFloat() * waveAmp
                return Offset(x, y)
            }

            // Subtle ambient backdrop inside track
            for (i in 0..5) {
                val sx = startX + usableW * (i / 5f)
                val sy = size.height * (0.18f + (i % 2) * 0.12f)
                drawCircle(
                    color = palette.accentSoft.copy(alpha = 0.14f),
                    radius = 2.2f,
                    center = Offset(sx, sy)
                )
            }

            // Full dashed trail ahead
            val fullPath = Path().apply {
                val p0 = pointAt(0f)
                moveTo(p0.x, p0.y)
                val steps = 48
                for (i in 1..steps) {
                    val p = pointAt(i / steps.toFloat())
                    lineTo(p.x, p.y)
                }
            }
            drawPath(
                path = fullPath,
                color = Color.White.copy(alpha = 0.18f),
                style = Stroke(
                    width = 6.5f,
                    cap = StrokeCap.Round,
                    pathEffect = PathEffect.dashPathEffect(floatArrayOf(14f, 14f), 0f)
                )
            )

            // Active glowing progress trail behind hero
            if (clamped > 0.005f) {
                val activePath = Path().apply {
                    val p0 = pointAt(0f)
                    moveTo(p0.x, p0.y)
                    val steps = (48 * clamped).toInt().coerceAtLeast(2)
                    for (i in 1..steps) {
                        val p = pointAt(clamped * (i / steps.toFloat()))
                        lineTo(p.x, p.y)
                    }
                }
                // Soft glow under active path
                drawPath(
                    path = activePath,
                    color = palette.accent.copy(alpha = 0.25f),
                    style = Stroke(width = 17f, cap = StrokeCap.Round)
                )
                drawPath(
                    path = activePath,
                    brush = Brush.horizontalGradient(
                        listOf(palette.accent.copy(alpha = 0.7f), palette.accentSoft),
                        startX = startX,
                        endX = startX + usableW * clamped
                    ),
                    style = Stroke(width = 7f, cap = StrokeCap.Round)
                )
            }

            // Story beat milestone dots from timestamps
            if (durationMs > 0L && timestamps.isNotEmpty()) {
                timestamps.forEach { seg ->
                    val r = (seg.startMs.toFloat() / durationMs.toFloat()).coerceIn(0f, 0.96f)
                    val pt = pointAt(r)
                    val passed = clamped >= r
                    drawCircle(
                        color = if (passed) palette.accent else palette.bgTop,
                        radius = if (seg.voix == "ENFANT") 7f else 5.5f,
                        center = pt
                    )
                    drawCircle(
                        color = if (passed) palette.accentSoft else Color.White.copy(alpha = 0.35f),
                        radius = if (seg.voix == "ENFANT") 7f else 5.5f,
                        center = pt,
                        style = Stroke(width = 2.2f)
                    )
                }
            }

            // Destination landmark at end of trail
            val goalPt = pointAt(1f)
            when (universe) {
                UniverseTheme.MEDIEVAL -> drawCastleVector(
                    center = Offset(goalPt.x, goalPt.y - 12f),
                    scale = 1.2f,
                    bodyColor = palette.bgTop,
                    windowColor = palette.accent,
                    flagPhase = activePhase
                )
                UniverseTheme.SPACE -> drawRingedPlanetVector(
                    center = Offset(goalPt.x, goalPt.y - 6f),
                    radius = 17f,
                    planetColor = palette.accent,
                    ringColor = palette.accentSoft
                )
                UniverseTheme.NINJA -> drawPagodaVector(
                    center = Offset(goalPt.x, goalPt.y - 10f),
                    scale = 1.15f,
                    color = palette.bgTop,
                    accent = palette.accent
                )
                UniverseTheme.ADVENTURE -> drawIslandVector(
                    center = Offset(goalPt.x, goalPt.y - 6f),
                    scale = 1.2f,
                    sandColor = palette.accentSoft,
                    palmColor = palette.accent
                )
                UniverseTheme.SUPERHERO -> drawBeaconTowerVector(
                    center = Offset(goalPt.x, goalPt.y - 10f),
                    scale = 1.25f,
                    towerColor = palette.bgTop,
                    glowColor = palette.accent,
                    phase = activePhase
                )
            }

            // Animated hero token on the curve
            val heroPt = pointAt(clamped)
            val bobY = if (isPlaying && animationEnabled) sin(activePhase * 2f) * 5.5f else 0f
            val heroCenter = Offset(heroPt.x, heroPt.y - 16f + bobY)

            // Soft halo behind hero
            val haloRadius = 32f + if (isPlaying && animationEnabled) sin(activePhase * 2f) * 4f else 0f
            drawCircle(
                brush = Brush.radialGradient(
                    listOf(palette.accent.copy(alpha = 0.42f), Color.Transparent),
                    center = heroCenter,
                    radius = haloRadius
                ),
                radius = haloRadius,
                center = heroCenter
            )

            // Animated trailing sparkles when playing
            if (isPlaying && animationEnabled && clamped > 0.03f) {
                for (k in 1..3) {
                    val backR = (clamped - k * 0.032f).coerceAtLeast(0f)
                    val bp = pointAt(backR)
                    val alpha = (0.65f - k * 0.16f).coerceAtLeast(0.12f)
                    drawCircle(
                        color = palette.accentSoft.copy(alpha = alpha),
                        radius = (5.5f - k).coerceAtLeast(2f),
                        center = Offset(bp.x, bp.y - 14f + sin(activePhase + k) * 4f)
                    )
                }
            }

            // Custom vector hero avatar per universe (scaled up for high legibility)
            withTransform({
                scale(1.4f, 1.4f, pivot = heroCenter)
            }) {
                when (universe) {
                    UniverseTheme.MEDIEVAL -> drawKnightShieldToken(heroCenter, palette.accent, palette.accentSoft, palette.onAccent, activePhase)
                    UniverseTheme.SPACE -> drawRocketToken(heroCenter, palette.accent, palette.accentSoft, isPlaying && animationEnabled, activePhase)
                    UniverseTheme.NINJA -> drawNinjaToken(heroCenter, palette.accent, palette.accentSoft, activePhase)
                    UniverseTheme.ADVENTURE -> drawExplorerBoatToken(heroCenter, palette.accent, palette.accentSoft, palette.onAccent, activePhase)
                    UniverseTheme.SUPERHERO -> drawSuperheroEmblemToken(heroCenter, palette.accent, palette.accentSoft, palette.onAccent, activePhase)
                }
            }
        }
    }
}

/**
 * Delicate 5-bar animated equalizer shown when audio is playing.
 */
@Composable
fun MiniAudioVisualizer(
    isPlaying: Boolean,
    color: Color,
    modifier: Modifier = Modifier
) {
    val infinite = rememberInfiniteTransition(label = "eq")
    val phase by infinite.animateFloat(
        initialValue = 0f,
        targetValue = (2 * PI).toFloat(),
        animationSpec = infiniteRepeatable(tween(900, easing = LinearEasing)),
        label = "eqPhase"
    )
    Canvas(modifier = modifier.size(width = 24.dp, height = 14.dp)) {
        val barCount = 5
        val gap = 2.5f
        val barW = (size.width - gap * (barCount - 1)) / barCount
        for (i in 0 until barCount) {
            val hRatio = if (isPlaying) {
                0.28f + 0.72f * ((sin(phase + i * 1.15f) + 1f) * 0.5f)
            } else {
                0.25f
            }
            val barH = size.height * hRatio
            val left = i * (barW + gap)
            drawRoundRect(
                color = color,
                topLeft = Offset(left, size.height - barH),
                size = Size(barW, barH),
                cornerRadius = CornerRadius(barW / 2f, barW / 2f)
            )
        }
    }
}

// --- Custom Vector Primitives ---

private fun DrawScope.drawCastleVector(
    center: Offset,
    scale: Float,
    bodyColor: Color,
    windowColor: Color,
    flagPhase: Float
) {
    withTransform({
        translate(center.x, center.y)
        scale(scale, scale, Offset.Zero)
    }) {
        // Main keep
        drawRoundRect(bodyColor, topLeft = Offset(-14f, -14f), size = Size(28f, 24f), cornerRadius = CornerRadius(2f, 2f))
        // Battlements
        for (i in -1..1) {
            drawRect(bodyColor, topLeft = Offset(i * 9f - 3f, -19f), size = Size(6f, 6f))
        }
        // Central tower spire
        val roof = Path().apply {
            moveTo(-7f, -18f)
            lineTo(0f, -30f)
            lineTo(7f, -18f)
            close()
        }
        drawPath(roof, windowColor.copy(alpha = 0.85f))
        // Waving flag
        drawLine(windowColor, Offset(0f, -30f), Offset(0f, -38f), strokeWidth = 1.6f)
        val flagTip = sin(flagPhase * 2f) * 2f
        val flag = Path().apply {
            moveTo(0f, -38f)
            lineTo(9f, -35f + flagTip)
            lineTo(0f, -32f)
            close()
        }
        drawPath(flag, windowColor)
        // Lit arched gate & windows
        drawRoundRect(windowColor, topLeft = Offset(-3.5f, 0f), size = Size(7f, 10f), cornerRadius = CornerRadius(3.5f, 3.5f))
        drawCircle(windowColor.copy(alpha = 0.9f), radius = 2.2f, center = Offset(-7f, -6f))
        drawCircle(windowColor.copy(alpha = 0.9f), radius = 2.2f, center = Offset(7f, -6f))
    }
}

private fun DrawScope.drawRingedPlanetVector(
    center: Offset,
    radius: Float,
    planetColor: Color,
    ringColor: Color
) {
    drawCircle(
        brush = Brush.radialGradient(
            listOf(ringColor, planetColor),
            center = Offset(center.x - radius * 0.3f, center.y - radius * 0.3f),
            radius = radius * 1.3f
        ),
        radius = radius,
        center = center
    )
    rotate(degrees = -18f, pivot = center) {
        drawOval(
            color = ringColor.copy(alpha = 0.78f),
            topLeft = Offset(center.x - radius * 1.7f, center.y - radius * 0.36f),
            size = Size(radius * 3.4f, radius * 0.72f),
            style = Stroke(width = 2.6f)
        )
    }
}

private fun DrawScope.drawPagodaVector(
    center: Offset,
    scale: Float,
    color: Color,
    accent: Color
) {
    withTransform({
        translate(center.x, center.y)
        scale(scale, scale, Offset.Zero)
    }) {
        // Two curved roofs
        val roof1 = Path().apply {
            moveTo(-18f, -2f)
            quadraticTo(0f, -10f, 18f, -2f)
            lineTo(12f, 2f)
            lineTo(-12f, 2f)
            close()
        }
        val roof2 = Path().apply {
            moveTo(-13f, -13f)
            quadraticTo(0f, -21f, 13f, -13f)
            lineTo(8f, -9f)
            lineTo(-8f, -9f)
            close()
        }
        drawRect(color, topLeft = Offset(-9f, 2f), size = Size(18f, 10f))
        drawRect(color, topLeft = Offset(-6f, -9f), size = Size(12f, 8f))
        drawPath(roof1, accent.copy(alpha = 0.85f))
        drawPath(roof2, accent)
        drawLine(accent, Offset(0f, -18f), Offset(0f, -25f), strokeWidth = 2f)
        drawCircle(accent, radius = 2.2f, center = Offset(0f, 7f))
    }
}

private fun DrawScope.drawIslandVector(
    center: Offset,
    scale: Float,
    sandColor: Color,
    palmColor: Color
) {
    withTransform({
        translate(center.x, center.y)
        scale(scale, scale, Offset.Zero)
    }) {
        // Sand mound
        drawArc(
            color = sandColor,
            startAngle = 180f,
            sweepAngle = 180f,
            useCenter = true,
            topLeft = Offset(-16f, -2f),
            size = Size(32f, 18f)
        )
        // Curved palm trunk
        val trunk = Path().apply {
            moveTo(-2f, 0f)
            quadraticTo(-6f, -11f, 1f, -20f)
        }
        drawPath(trunk, Color(0xFFB45309), style = Stroke(width = 3.2f, cap = StrokeCap.Round))
        // Palm fronds
        val tip = Offset(1f, -20f)
        listOf(-2.5f to -1f, 2.5f to -1f, -2f to 1.2f, 2.2f to 1.2f).forEach { (dx, dy) ->
            drawLine(palmColor, tip, Offset(tip.x + dx * 4.5f, tip.y + dy * 4.5f), strokeWidth = 2.6f, cap = StrokeCap.Round)
        }
    }
}

private fun DrawScope.drawBeaconTowerVector(
    center: Offset,
    scale: Float,
    towerColor: Color,
    glowColor: Color,
    phase: Float
) {
    withTransform({
        translate(center.x, center.y)
        scale(scale, scale, Offset.Zero)
    }) {
        drawRect(towerColor, topLeft = Offset(-8f, -12f), size = Size(16f, 22f))
        drawRect(towerColor, topLeft = Offset(-4f, -22f), size = Size(8f, 10f))
        val pulse = 7f + sin(phase * 2f) * 2.5f
        drawCircle(glowColor.copy(alpha = 0.35f), radius = pulse, center = Offset(0f, -24f))
        drawCircle(glowColor, radius = 3.8f, center = Offset(0f, -24f))
    }
}

private fun DrawScope.drawKnightShieldToken(
    center: Offset,
    accent: Color,
    soft: Color,
    onAccent: Color,
    phase: Float
) {
    val tilt = sin(phase * 2f) * 6f
    rotate(tilt, pivot = center) {
        val shield = Path().apply {
            moveTo(center.x, center.y - 13f)
            lineTo(center.x + 11f, center.y - 9f)
            lineTo(center.x + 9f, center.y + 4f)
            lineTo(center.x, center.y + 13f)
            lineTo(center.x - 9f, center.y + 4f)
            lineTo(center.x - 11f, center.y - 9f)
            close()
        }
        drawPath(shield, accent)
        drawPath(shield, soft, style = Stroke(width = 2f))
        // Emblem cross
        drawLine(onAccent, Offset(center.x, center.y - 7f), Offset(center.x, center.y + 7f), strokeWidth = 2.4f, cap = StrokeCap.Round)
        drawLine(onAccent, Offset(center.x - 5.5f, center.y - 1.5f), Offset(center.x + 5.5f, center.y - 1.5f), strokeWidth = 2.4f, cap = StrokeCap.Round)
    }
}

private fun DrawScope.drawRocketToken(
    center: Offset,
    accent: Color,
    soft: Color,
    firing: Boolean,
    phase: Float
) {
    withTransform({
        translate(center.x, center.y)
        rotate(12f, Offset.Zero)
    }) {
        // Exhaust flame
        if (firing) {
            val flameLen = 10f + sin(phase * 4f) * 4f
            val flame = Path().apply {
                moveTo(-10f, -3.5f)
                lineTo(-10f - flameLen, 0f)
                lineTo(-10f, 3.5f)
                close()
            }
            drawPath(flame, Color(0xFFF59E0B))
        }
        // Fins
        val topFin = Path().apply { moveTo(-8f, -5f); lineTo(-13f, -10f); lineTo(-3f, -5f); close() }
        val botFin = Path().apply { moveTo(-8f, 5f); lineTo(-13f, 10f); lineTo(-3f, 5f); close() }
        drawPath(topFin, accent)
        drawPath(botFin, accent)
        // Body
        val body = Path().apply {
            moveTo(-10f, -5.5f)
            lineTo(6f, -5.5f)
            quadraticTo(14f, 0f, 6f, 5.5f)
            lineTo(-10f, 5.5f)
            close()
        }
        drawPath(body, soft)
        // Porthole window
        drawCircle(Color(0xFF0A1026), radius = 3.2f, center = Offset(2f, 0f))
        drawCircle(accent, radius = 1.8f, center = Offset(2f, 0f))
    }
}

private fun DrawScope.drawNinjaToken(
    center: Offset,
    accent: Color,
    soft: Color,
    phase: Float
) {
    // Flowing scarf behind
    val scarfWave = sin(phase * 3f) * 3.5f
    val scarf = Path().apply {
        moveTo(center.x - 4f, center.y)
        quadraticTo(center.x - 14f, center.y - 4f + scarfWave, center.x - 22f, center.y + scarfWave)
    }
    drawPath(scarf, accent, style = Stroke(width = 3.5f, cap = StrokeCap.Round))
    // Spinning shuriken / ninja star
    rotate(degrees = (phase * 180f / PI.toFloat()), pivot = center) {
        val star = Path().apply {
            for (i in 0 until 8) {
                val angle = (i * PI / 4.0)
                val r = if (i % 2 == 0) 12.5f else 4.8f
                val px = center.x + (cos(angle) * r).toFloat()
                val py = center.y + (sin(angle) * r).toFloat()
                if (i == 0) moveTo(px, py) else lineTo(px, py)
            }
            close()
        }
        drawPath(star, soft)
        drawCircle(accent, radius = 3.2f, center = center)
    }
}

private fun DrawScope.drawExplorerBoatToken(
    center: Offset,
    accent: Color,
    soft: Color,
    onAccent: Color,
    phase: Float
) {
    val rock = sin(phase * 2f) * 7f
    rotate(rock, pivot = center) {
        // Hull
        val hull = Path().apply {
            moveTo(center.x - 12f, center.y + 2f)
            lineTo(center.x + 12f, center.y + 2f)
            lineTo(center.x + 8f, center.y + 9f)
            lineTo(center.x - 8f, center.y + 9f)
            close()
        }
        drawPath(hull, accent)
        // Mast & sail
        drawLine(soft, Offset(center.x - 1f, center.y + 2f), Offset(center.x - 1f, center.y - 12f), strokeWidth = 2f)
        val sail = Path().apply {
            moveTo(center.x - 1f, center.y - 11f)
            quadraticTo(center.x + 10f, center.y - 5f, center.x - 1f, center.y)
            close()
        }
        drawPath(sail, soft)
        drawCircle(onAccent, radius = 1.6f, center = Offset(center.x, center.y + 5.5f))
    }
}

private fun DrawScope.drawSuperheroEmblemToken(
    center: Offset,
    accent: Color,
    soft: Color,
    onAccent: Color,
    phase: Float
) {
    // Fluttering cape trail
    val wave = sin(phase * 3f) * 4f
    val cape = Path().apply {
        moveTo(center.x - 4f, center.y - 4f)
        lineTo(center.x - 20f, center.y - 1f + wave)
        lineTo(center.x - 17f, center.y + 7f + wave)
        lineTo(center.x - 4f, center.y + 4f)
        close()
    }
    drawPath(cape, Color(0xFFEF4444).copy(alpha = 0.85f))
    // Diamond crest
    val crest = Path().apply {
        moveTo(center.x, center.y - 13f)
        lineTo(center.x + 12f, center.y - 3f)
        lineTo(center.x, center.y + 13f)
        lineTo(center.x - 12f, center.y - 3f)
        close()
    }
    drawPath(crest, accent)
    drawPath(crest, soft, style = Stroke(width = 2f))
    // Lightning bolt inside crest
    val bolt = Path().apply {
        moveTo(center.x + 2f, center.y - 7f)
        lineTo(center.x - 4f, center.y + 0.5f)
        lineTo(center.x + 0.5f, center.y + 0.5f)
        lineTo(center.x - 2f, center.y + 7.5f)
        lineTo(center.x + 4.5f, center.y - 0.5f)
        lineTo(center.x, center.y - 0.5f)
        close()
    }
    drawPath(bolt, onAccent)
}
