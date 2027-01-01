import type { RootScreens, RootTexts } from "../root-screens";

const texts: RootTexts = {
  lang: "ru",
  dir: "ltr",
  missingChunkTitle: "Приложение обновлено",
  missingChunk: "Страница не загрузилась, возможно, приложение обновилось. Перезагрузите страницу.",
  reload: "Перезагрузить",
  errorTitle: "Что-то пошло не так",
  errorDescription: "Произошла непредвиденная ошибка. Попробуйте ещё раз или вернитесь позже.",
  retry: "Попробовать снова",
  errorDetails: "Подробности",
  notFound: "Страница не найдена",
  notFoundDescription: "По этому адресу ничего нет.",
  home: "На главную",
  starterEyebrow: "Начало работы",
  starterHint: () => <span>Загрузите метал-песню, чтобы создать бас-партию.</span>,
};

const russian: RootScreens = {
  resolveLocale: () => "ru",
  texts: () => texts,
};

export default russian;
