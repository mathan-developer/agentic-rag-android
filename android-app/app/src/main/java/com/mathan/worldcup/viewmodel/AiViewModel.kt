package com.mathan.worldcup.viewmodel

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mathan.worldcup.data.repository.AiRepository
import com.mathan.worldcup.redux.*
import com.mathan.worldcup.redux.ai.AiAction
import com.mathan.worldcup.redux.ai.AiMiddleware
import com.mathan.worldcup.redux.ai.AiState
import com.mathan.worldcup.redux.ai.reducer
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class AiViewModel @Inject constructor(
    private val repository: AiRepository
) : ViewModel() {

    private val middleware = AiMiddleware(repository)
    private val store = Store(
        initialState = AiState(),
        reducer = reducer,
        middlewares = listOf(middleware)
    )

    val state: StateFlow<AiState> = store.state

    fun dispatch(action: AiAction) {
        viewModelScope.launch(Dispatchers.IO) {
            Log.d("AiViewModel", "Current thread: ${Thread.currentThread().name}")
            store.dispatch(action)
        }
    }
}
