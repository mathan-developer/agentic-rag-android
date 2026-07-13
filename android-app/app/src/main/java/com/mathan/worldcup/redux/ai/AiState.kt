package com.mathan.worldcup.redux.ai

import com.mathan.worldcup.redux.Reducer
import com.mathan.worldcup.redux.State

data class AiState(
    val answer: String = "",
    val isLoading: Boolean = false,
    val error: String? = null,
    val selectedFileName: String? = null,
    val fileBytes: ByteArray? = null,
    val fileMime: String? = null
) : State

val reducer: Reducer<AiState> = { state, action ->
    when (action) {
        is AiAction.AskQuestion -> state.copy(isLoading = true, error = null, answer = "")
        is AiAction.AskWithFile -> state.copy(isLoading = true, error = null, answer = "")
        is AiAction.AnswerToken -> state.copy(answer = state.answer + action.token)
        is AiAction.StreamCompleted -> state.copy(isLoading = false)
        is AiAction.Error -> state.copy(isLoading = false, error = action.message)
        is AiAction.ClearAnswer -> state.copy(answer = "")
        is AiAction.AttachFile -> state.copy(
            selectedFileName = action.name,
            fileBytes = action.bytes,
            fileMime = action.mime,
            error = null
        )
        is AiAction.ClearFile -> state.copy(
            selectedFileName = null,
            fileBytes = null,
            fileMime = null
        )
        else -> state
    }
}
