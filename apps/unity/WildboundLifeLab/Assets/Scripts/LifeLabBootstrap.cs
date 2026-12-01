using UnityEngine;

namespace Wildbound
{
    public static class LifeLabBootstrap
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void StartLifeLab()
        {
            if (Object.FindAnyObjectByType<WildboundLifeLab>() != null) return;
            new GameObject("Wildbound Life Lab").AddComponent<WildboundLifeLab>();
        }
    }
}
