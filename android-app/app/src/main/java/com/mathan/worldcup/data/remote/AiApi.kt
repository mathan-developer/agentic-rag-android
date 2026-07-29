package com.mathan.worldcup.data.remote

import okhttp3.MultipartBody
import okhttp3.RequestBody
import okhttp3.ResponseBody
import retrofit2.http.Body
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Streaming

interface AiApi {
    @POST("ask")
    suspend fun askQuestion(@Body request: AiRequest): AiResponse

    @Streaming
    @POST("ask/stream")
    suspend fun askQuestionStream(@Body request: AiRequest): ResponseBody

    @Streaming
    @Multipart
    @POST("ask/file/stream")
    suspend fun askWithFileStream(
        @Part("question") question: RequestBody,
        @Part file: MultipartBody.Part
    ): ResponseBody

    /** Fridge Chef: question is required, image is optional (Retrofit skips
     *  null parts, so text-only requests are plain multipart without a file). */
    @Streaming
    @Multipart
    @POST("cook/stream")
    suspend fun cookStream(
        @Part("question") question: RequestBody,
        @Part file: MultipartBody.Part?
    ): ResponseBody
}

data class AiRequest(val question: String)
data class AiResponse(val answer: String)
