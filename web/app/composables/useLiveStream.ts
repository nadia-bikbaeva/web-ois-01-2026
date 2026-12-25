export type LiveConnection = 'connected' | 'reconnecting'

/** Общее состояние соединения для индикатора в шапке. Пишет только поток мест. */
export const useLiveConnection = () =>
  useState<LiveConnection>('live-connection', () => 'reconnecting')

/**
 * Счётчик «вкладку снова показали после долгого скрытия». Страницы следят за ним
 * и перечитывают данные (за время скрытия мог измениться статус или состав афиши,
 * чего нет в снапшоте).
 */
export const useWakeUp = () => useState<number>('live-wake', () => 0)

const HIDE_CLOSE_MS = 60_000

/**
 * Закрывает поток, если вкладка скрыта дольше минуты, и открывает заново, когда её
 * показали. Числа после возвращения верные: у мест — по снапшоту, у зрителей — по
 * повторной подписке (сервер при подписке сразу шлёт текущее число).
 *
 * Короткий alt-tab (секунды) поток не рвёт — таймер сбрасывается на `visible`.
 */
export function useTabVisibility(open: () => void, close: () => void, onShownAfterHide?: () => void) {
  let hideTimer: ReturnType<typeof setTimeout> | undefined
  let closedByHide = false

  function onVisibilityChange() {
    if (document.visibilityState === 'hidden') {
      clearTimeout(hideTimer)
      hideTimer = setTimeout(() => {
        close()
        closedByHide = true
      }, HIDE_CLOSE_MS)
    } else {
      clearTimeout(hideTimer)
      hideTimer = undefined
      if (closedByHide) {
        closedByHide = false
        open()
        onShownAfterHide?.()
      }
    }
  }

  return {
    start: () => document.addEventListener('visibilitychange', onVisibilityChange),
    stop: () => {
      clearTimeout(hideTimer)
      document.removeEventListener('visibilitychange', onVisibilityChange)
    },
  }
}
