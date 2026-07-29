package com.mathan.worldcup.data.repository

import com.mathan.worldcup.data.remote.AiApi
import com.mathan.worldcup.data.remote.AiRequest
import com.mathan.worldcup.data.remote.AiResponse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import javax.inject.Inject

class AiRepository @Inject constructor(
    private val api: AiApi
) {
    suspend fun askQuestion(question: String): AiResponse {
        return api.askQuestion(AiRequest(question))
    }

    fun askQuestionStream(question: String): Flow<String> = flow {
        val body = api.askQuestionStream(AiRequest(question))
        body.byteStream().bufferedReader().use { reader ->
            val buffer = CharArray(256)
            while (true) {
                val count = reader.read(buffer)
                if (count == -1) break
                if (count > 0) emit(String(buffer, 0, count))
            }
        }
    }.flowOn(Dispatchers.IO)

    fun askWithFileStream(
        question: String,
        bytes: ByteArray,
        mime: String,
        name: String
    ): Flow<String> = flow {
        val questionPart = question.toRequestBody("text/plain".toMediaType())
        val filePart = MultipartBody.Part.createFormData(
            "file", name, bytes.toRequestBody(mime.toMediaType())
        )
        val body = api.askWithFileStream(questionPart, filePart)
        body.byteStream().bufferedReader().use { reader ->
            val buffer = CharArray(256)
            while (true) {
                val count = reader.read(buffer)
                if (count == -1) break
                if (count > 0) emit(String(buffer, 0, count))
            }
        }
    }.flowOn(Dispatchers.IO)

    /** Fridge Chef: ingredients as text and/or a fridge photo. */
    fun cookStream(
        question: String,
        imageBytes: ByteArray? = null,
        imageMime: String? = null,
        imageName: String? = null
    ): Flow<String> = flow {
        val questionPart = question.toRequestBody("text/plain".toMediaType())
        val filePart = if (imageBytes != null && imageMime != null) {
            MultipartBody.Part.createFormData(
                "file",
                imageName ?: "fridge.jpg",
                imageBytes.toRequestBody(imageMime.toMediaType())
            )
        } else null
        val body = api.cookStream(questionPart, filePart)
        body.byteStream().bufferedReader().use { reader ->
            val buffer = CharArray(256)
            while (true) {
                val count = reader.read(buffer)
                if (count == -1) break
                if (count > 0) emit(String(buffer, 0, count))
            }
        }
    }.flowOn(Dispatchers.IO)
}
