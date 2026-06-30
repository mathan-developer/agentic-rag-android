package com.mathan.worldcup.redux.ai

import com.mathan.worldcup.redux.Reducer
import com.mathan.worldcup.redux.State

data class AiState(
    val answer: String = "",
    val isLoading: Boolean = false,
    val error: String? = null
) : State

val reducer: Reducer<AiState> = { state, action ->
    when (action) {
        is AiAction.AskQuestion -> state.copy(isLoading = true, error = null, answer = "")
        is AiAction.AnswerToken -> state.copy(answer = state.answer + action.token)
        is AiAction.StreamCompleted -> state.copy(isLoading = false)
        is AiAction.Error -> state.copy(isLoading = false, error = action.message)
        is AiAction.ClearAnswer -> state.copy(answer = "")
        else -> state
    }
}
