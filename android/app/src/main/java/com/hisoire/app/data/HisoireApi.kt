package com.hisoire.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

@Serializable
data class HeroDto(
    val id: String,
    val prenom: String,
    val age: Int,
    val classe: String,
    val niveau_lecture: String,
    val apparence: String,
    val caractere: String,
    val univers: String,
    val style_graphique: String,
    val proches: List<String> = emptyList(),
    val gouts_enfant: String = "",
    val valeurs_parent: String = ""
)

@Serializable
data class SituationDto(
    val id: String,
    val hero_id: String,
    val chapitre_cible: Int,
    val choix_enfant: String = "",
    val avis_precedent: String = ""
)

@Serializable
data class BackofficeRowDto(
    val enfant: String,
    val univers: String,
    val chapitre: String,
    val statut: String,
    val attente: String = "",
    val derniere_lettre: String? = null,
    val relances: Int = 0,
    val histoires_terminees: Int = 0
)

@Serializable
data class InitialDataDto(
    val heroes: List<HeroDto>,
    val situations: List<SituationDto>,
    val backoffice: List<BackofficeRowDto>
)

@Serializable
data class VoiceBlockDto(val voix: String, val texte: String)

@Serializable
data class ChapterDraftDto(
    val titre_chapitre: String,
    val accroche: String,
    val blocs: List<VoiceBlockDto>
)

@Serializable
data class ReviewDto(val score_total: Int)

@Serializable
data class GenerationResponseDto(
    val hero: HeroDto,
    val situation: SituationDto,
    val best_draft: ChapterDraftDto,
    val best_review: ReviewDto,
    val total_cost_eur: Double,
    val letter_url: String
)

@Serializable
data class TimestampSegmentDto(
    val index: Int,
    val voix: String,
    val texte: String,
    val startMs: Long,
    val endMs: Long
)

@Serializable
data class AudioResponseDto(
    val audio_url: String,
    val engine: String,
    val timestamps: List<TimestampSegmentDto> = emptyList()
)

@Serializable
data class GenerateChapterReq(
    val situation_id: String,
    val choix_override: String? = null,
    val avis_override: String? = null,
    val avis_parent: String? = null,
    val vocal_enfant_texte: String? = null
)

@Serializable
data class CreateHeroReq(
    val prenom: String,
    val age: Int,
    val classe: String,
    val univers: String,
    val style_graphique: String = "BD européenne",
    val niveau_lecture: String,
    val apparence: String,
    val caractere: String,
    val proches: List<String>,
    val gouts_enfant: String,
    val valeurs_parent: String
)

@Serializable
data class AudioReq(
    val situation_id: String,
    val voice: String,
    val speed: Float,
    val duo_mode: Boolean
)

@Serializable
data class ParentFeedbackReq(
    val choix_enfant: String = "",
    val avis_enfant: String = "",
    val avis_parent: String = "",
    val vocal_enfant_texte: String = ""
)

@Serializable
data class ParentFeedbackRes(
    val ok: Boolean,
    val feedback_id: String,
    val received_at: String,
    val message: String
)

class HisoireApi {
    private val json = Json { ignoreUnknownKeys = true }
    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .build()

    // Par défaut 127.0.0.1 via adb reverse (ou IP Wi-Fi modifiable dans Paramètres)
    var baseUrl: String = "http://127.0.0.1:8000"

    suspend fun fetchInitialData(): InitialDataDto = withContext(Dispatchers.IO) {
        val req = Request.Builder().url("$baseUrl/api/data").get().build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) error("HTTP ${res.code}")
            json.decodeFromString(res.body!!.string())
        }
    }

    suspend fun generateChapter(payload: GenerateChapterReq): GenerationResponseDto = withContext(Dispatchers.IO) {
        val body = json.encodeToString(payload).toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$baseUrl/api/chapters/generate").post(body).build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) error("HTTP ${res.code}")
            json.decodeFromString(res.body!!.string())
        }
    }

    suspend fun generateAudio(payload: AudioReq): AudioResponseDto = withContext(Dispatchers.IO) {
        val body = json.encodeToString(payload).toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$baseUrl/api/audio/generate").post(body).build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) error("HTTP ${res.code}")
            json.decodeFromString(res.body!!.string())
        }
    }

    suspend fun createHero(payload: CreateHeroReq): String = withContext(Dispatchers.IO) {
        val body = json.encodeToString(payload).toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$baseUrl/api/heroes").post(body).build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) error("HTTP ${res.code}")
            res.body!!.string()
        }
    }

    suspend fun updateHero(heroId: String, payload: CreateHeroReq): String = withContext(Dispatchers.IO) {
        val body = json.encodeToString(payload).toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$baseUrl/api/heroes/$heroId").put(body).build()
        client.newCall(req).execute().use { res ->
            if (!res.isSuccessful) error("HTTP ${res.code}")
            res.body!!.string()
        }
    }

    suspend fun uploadDrawing(situationId: String, bytes: ByteArray, filename: String): Boolean =
        withContext(Dispatchers.IO) {
            val part = MultipartBody.Builder().setType(MultipartBody.FORM)
                .addFormDataPart("file", filename, bytes.toRequestBody("image/jpeg".toMediaType()))
                .build()
            val req = Request.Builder().url("$baseUrl/api/situations/$situationId/drawing").post(part).build()
            client.newCall(req).execute().use { it.isSuccessful }
        }

    suspend fun uploadVoice(situationId: String, bytes: ByteArray, filename: String): Boolean =
        withContext(Dispatchers.IO) {
            val part = MultipartBody.Builder().setType(MultipartBody.FORM)
                .addFormDataPart("file", filename, bytes.toRequestBody("audio/mp4".toMediaType()))
                .build()
            val req = Request.Builder().url("$baseUrl/api/situations/$situationId/voice").post(part).build()
            client.newCall(req).execute().use { it.isSuccessful }
        }

    suspend fun validateBackoffice(enfant: String): Boolean = withContext(Dispatchers.IO) {
        val emptyBody = "".toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$baseUrl/api/backoffice/$enfant/validate").post(emptyBody).build()
        client.newCall(req).execute().use { it.isSuccessful }
    }

    suspend fun sendParentFeedback(situationId: String, payload: ParentFeedbackReq): ParentFeedbackRes =
        withContext(Dispatchers.IO) {
            val body = json.encodeToString(payload).toRequestBody("application/json".toMediaType())
            val req = Request.Builder().url("$baseUrl/api/situations/$situationId/feedback").post(body).build()
            client.newCall(req).execute().use { res ->
                if (!res.isSuccessful) error("HTTP ${res.code}")
                json.decodeFromString(res.body!!.string())
            }
        }
}
