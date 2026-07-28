package com.mathan.worldcup.redux.ai

import com.mathan.worldcup.data.repository.AiRepository
import com.mathan.worldcup.redux.Action
import com.mathan.worldcup.redux.Middleware
import com.mathan.worldcup.redux.Store

class AiMiddleware(private val repository: AiRepository) : Middleware<AiState> {
    override suspend fun process(state: AiState, action: Action, store: Store<AiState>) {
        when (action) {
            is AiAction.AskQuestion -> {
                try {
                    repository.askQuestionStream(action.question).collect { token ->
                        store.dispatch(AiAction.AnswerToken(token))
                    }
                    store.dispatch(AiAction.StreamCompleted)
                } catch (e: Exception) {
                    store.dispatch(AiAction.Error(e.message ?: "Unknown Error"))
                }
            }

            is AiAction.AskWithFile -> {
                val bytes = state.fileBytes
                val mime = state.fileMime
                val name = state.selectedFileName
                if (bytes == null || mime == null || name == null) {
                    store.dispatch(AiAction.Error("No file selected"))
                    return
                }
                try {
                    repository.askWithFileStream(action.question, bytes, mime, name)
                        .collect { token ->
                            store.dispatch(AiAction.AnswerToken(token))
                        }
                    store.dispatch(AiAction.StreamCompleted)
                } catch (e: Exception) {
                    store.dispatch(AiAction.Error(e.message ?: "Unknown Error"))
                }
            }
        }
    }
}
