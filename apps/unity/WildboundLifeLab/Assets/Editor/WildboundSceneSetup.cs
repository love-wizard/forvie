using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Wildbound.Editor
{
    public static class WildboundSceneSetup
    {
        private const string ScenePath = "Assets/Scenes/LifeLab.unity";

        [MenuItem("Wildbound/Create Life Lab Scene")]
        public static void Create()
        {
            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Scenes"));
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            new GameObject("Wildbound Life Lab").AddComponent<WildboundLifeLab>();
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            Selection.activeGameObject = GameObject.Find("Wildbound Life Lab");
            Debug.Log("Wildbound Life Lab scene created: " + ScenePath);
        }
    }
}
