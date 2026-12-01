using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace Wildbound
{
    public sealed class WildboundLifeLab : MonoBehaviour
    {
        [Header("Prototype interaction")]
        [SerializeField] private float holdDelay = 0.28f;
        [SerializeField] private float petThresholdPixels = 12f;
        [SerializeField] private float dragWorldScale = 0.005f;

        private readonly PetStateMachine state = new PetStateMachine();
        private Camera sceneCamera;
        private Transform petRoot;
        private Transform body;
        private Transform head;
        private Transform tail;
        private Transform leftEye;
        private Transform rightEye;
        private AudioSource audioSource;
        private AudioClip liftSound;
        private AudioClip landSound;
        private AudioClip pokeSound;
        private Vector2 pointerStart;
        private Vector2 pointerNow;
        private bool pointerActive;
        private bool pointerMoved;
        private float pointerStartTime;
        private float lastPetHaptic;
        private Vector3 settleVelocity;
        private bool soundEnabled = true;
        private bool hapticsEnabled = true;
        private bool showSettings;
        private GUIStyle titleStyle;
        private GUIStyle smallStyle;
        private GUIStyle labelStyle;
        private GUIStyle hintStyle;

        private static readonly Color Forest = new Color(0.065f, 0.17f, 0.18f);
        private static readonly Color Moss = new Color(0.24f, 0.43f, 0.36f);
        private static readonly Color Sage = new Color(0.48f, 0.62f, 0.43f);
        private static readonly Color Ivory = new Color(0.82f, 0.78f, 0.59f);
        private static readonly Color Amber = new Color(0.88f, 0.58f, 0.26f);

#if UNITY_IOS && !UNITY_EDITOR
        [DllImport("__Internal")] private static extern void WildboundHaptic(int style);
#endif

        private void Awake()
        {
            Application.targetFrameRate = 60;
            soundEnabled = PlayerPrefs.GetInt("soundEnabled", 1) == 1;
            hapticsEnabled = PlayerPrefs.GetInt("hapticsEnabled", 1) == 1;
            BuildEnvironment();
            BuildPet();
            audioSource = gameObject.AddComponent<AudioSource>();
            audioSource.playOnAwake = false;
            audioSource.volume = 0.22f;
            liftSound = Chirp("Lift", 490, 690, 0.16f);
            landSound = Chirp("Land", 400, 220, 0.20f);
            pokeSound = Chirp("Poke", 760, 500, 0.13f);
        }

        private void BuildEnvironment()
        {
            var cameraObject = new GameObject("Life Lab Camera");
            sceneCamera = cameraObject.AddComponent<Camera>();
            cameraObject.tag = "MainCamera";
            sceneCamera.clearFlags = CameraClearFlags.SolidColor;
            sceneCamera.backgroundColor = Forest;
            sceneCamera.fieldOfView = 43;
            sceneCamera.allowHDR = true;
            cameraObject.transform.position = new Vector3(0, 1.7f, 6.8f);
            cameraObject.transform.LookAt(new Vector3(0, 0.75f, 0));

            RenderSettings.ambientLight = new Color(0.33f, 0.42f, 0.38f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = Forest;
            RenderSettings.fogDensity = 0.035f;

            var key = new GameObject("Warm key light").AddComponent<Light>();
            key.type = LightType.Directional;
            key.color = new Color(1f, 0.84f, 0.66f);
            key.intensity = 1.5f;
            key.shadows = LightShadows.Soft;
            key.transform.rotation = Quaternion.Euler(44, -30, 0);
            var fill = new GameObject("Cool rim light").AddComponent<Light>();
            fill.type = LightType.Directional;
            fill.color = new Color(0.48f, 0.75f, 0.74f);
            fill.intensity = 0.45f;
            fill.transform.rotation = Quaternion.Euler(25, 145, 0);

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "Forest floor";
            ground.transform.localScale = new Vector3(2.5f, 1, 2.5f);
            ground.transform.position = new Vector3(0, -0.47f, 0);
            ground.GetComponent<Renderer>().sharedMaterial = MakeMaterial(new Color(0.13f, 0.24f, 0.20f), 0.08f);

            var random = new System.Random(17);
            for (var index = 0; index < 14; index++)
            {
                var angle = index * Mathf.PI * 2f / 14f;
                var radius = 2.6f + (float)random.NextDouble() * 1.3f;
                var rock = Primitive("Stone " + index, PrimitiveType.Sphere, null,
                    new Vector3(Mathf.Cos(angle) * radius, -0.35f, Mathf.Sin(angle) * radius),
                    new Vector3(0.26f, 0.12f, 0.20f),
                    MakeMaterial(index % 3 == 0 ? new Color(0.38f, 0.40f, 0.32f) : Moss, 0.03f));
                rock.transform.rotation = Quaternion.Euler(0, index * 37f, index * 11f);
            }
        }

        private void BuildPet()
        {
            petRoot = new GameObject("Forest 01 • creature root").transform;
            petRoot.position = Vector3.zero;

            body = new GameObject("Breathing body").transform;
            body.SetParent(petRoot, false);
            Primitive("Torso", PrimitiveType.Sphere, body, new Vector3(0, 0.48f, 0),
                new Vector3(0.78f, 0.88f, 0.62f), MakeMaterial(Sage, 0.25f));
            Primitive("Chest", PrimitiveType.Sphere, body, new Vector3(0, 0.43f, 0.53f),
                new Vector3(0.47f, 0.61f, 0.19f), MakeMaterial(Ivory, 0.08f));

            foreach (var x in new[] { -0.48f, 0.48f })
            {
                Primitive("Leg", PrimitiveType.Capsule, petRoot, new Vector3(x, -0.02f, 0.22f),
                    new Vector3(0.30f, 0.40f, 0.31f), MakeMaterial(Moss, 0.22f));
                Primitive("Paw", PrimitiveType.Sphere, petRoot, new Vector3(x, -0.30f, 0.39f),
                    new Vector3(0.32f, 0.13f, 0.35f), MakeMaterial(Moss, 0.23f));
            }

            head = new GameObject("Expressive head").transform;
            head.SetParent(petRoot, false);
            head.localPosition = new Vector3(0, 1.25f, 0.18f);
            Primitive("Face", PrimitiveType.Sphere, head, Vector3.zero,
                new Vector3(0.63f, 0.55f, 0.55f), MakeMaterial(Sage, 0.24f));
            Primitive("Muzzle", PrimitiveType.Sphere, head, new Vector3(0, -0.20f, 0.48f),
                new Vector3(0.39f, 0.26f, 0.31f), MakeMaterial(Ivory, 0.10f));
            Primitive("Nose", PrimitiveType.Sphere, head, new Vector3(0, -0.13f, 0.76f),
                new Vector3(0.09f, 0.065f, 0.055f), MakeMaterial(new Color(0.09f, 0.17f, 0.16f), 0.18f));
            foreach (var x in new[] { -0.43f, 0.43f })
            {
                var ear = Primitive("Leaf ear", PrimitiveType.Capsule, head,
                    new Vector3(x, 0.58f, -0.04f), new Vector3(0.24f, 0.48f, 0.13f), MakeMaterial(Moss, 0.22f));
                ear.transform.localRotation = Quaternion.Euler(0, 0, x < 0 ? 18 : -18);
                var inner = Primitive("Amber ear", PrimitiveType.Capsule, head,
                    new Vector3(x, 0.60f, 0.09f), new Vector3(0.11f, 0.34f, 0.05f), MakeMaterial(Amber, 0.15f));
                inner.transform.localRotation = ear.transform.localRotation;
                var eye = Primitive("Eye", PrimitiveType.Sphere, head,
                    new Vector3(x * 0.61f, 0.04f, 0.51f), new Vector3(0.09f, 0.12f, 0.06f),
                    MakeMaterial(new Color(0.07f, 0.15f, 0.14f), 0.45f));
                if (x < 0) leftEye = eye.transform; else rightEye = eye.transform;
                var branch = Primitive("Small antler", PrimitiveType.Cylinder, head,
                    new Vector3(x * 1.17f, 0.70f, -0.11f), new Vector3(0.025f, 0.18f, 0.025f),
                    MakeMaterial(Amber, 0.10f));
                branch.transform.localRotation = Quaternion.Euler(0, 0, x < 0 ? 23 : -23);
            }
            Primitive("Forehead mark", PrimitiveType.Sphere, head, new Vector3(0, 0.32f, 0.47f),
                new Vector3(0.13f, 0.04f, 0.025f), MakeMaterial(Amber, 0.15f));

            tail = new GameObject("Spring tail").transform;
            tail.SetParent(petRoot, false);
            tail.localPosition = new Vector3(0.61f, 0.20f, -0.32f);
            Primitive("Tail base", PrimitiveType.Sphere, tail, new Vector3(0.27f, 0.07f, 0),
                new Vector3(0.43f, 0.23f, 0.25f), MakeMaterial(Moss, 0.20f));
            Primitive("Tail plume", PrimitiveType.Sphere, tail, new Vector3(0.56f, 0.24f, 0),
                new Vector3(0.32f, 0.28f, 0.29f), MakeMaterial(Sage, 0.20f));
            Primitive("Tail tip", PrimitiveType.Sphere, tail, new Vector3(0.77f, 0.37f, 0),
                new Vector3(0.17f, 0.18f, 0.18f), MakeMaterial(Ivory, 0.08f));
        }

        private static GameObject Primitive(string name, PrimitiveType type, Transform parent, Vector3 position,
            Vector3 scale, Material material)
        {
            var value = GameObject.CreatePrimitive(type);
            value.name = name;
            if (parent != null) value.transform.SetParent(parent, false);
            value.transform.localPosition = position;
            value.transform.localScale = scale;
            value.GetComponent<Renderer>().sharedMaterial = material;
            return value;
        }

        private static Material MakeMaterial(Color color, float smoothness)
        {
            var shader = Shader.Find("Standard") ?? Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Legacy Shaders/Diffuse");
            var result = new Material(shader) { color = color };
            if (result.HasProperty("_Glossiness")) result.SetFloat("_Glossiness", smoothness);
            if (result.HasProperty("_Smoothness")) result.SetFloat("_Smoothness", smoothness);
            return result;
        }

        private void Update()
        {
            ReadPointer();
            var time = Time.time;
            if (state.State == PetState.Idle || state.State == PetState.Attentive)
            {
                body.localScale = Vector3.one * (1f + Mathf.Sin(time * 1.7f) * 0.013f);
                head.localRotation = Quaternion.Slerp(head.localRotation,
                    Quaternion.Euler(Mathf.Sin(time * 0.7f) * 2f, Mathf.Sin(time * 0.45f) * 4f, 0),
                    Time.deltaTime * 2f);
            }
            tail.localRotation = Quaternion.Euler(0, Mathf.Sin(time * 1.9f) * 8f, Mathf.Sin(time * 1.6f) * 8f);
            var blink = Mathf.Repeat(time, 3.9f) < 0.13f ? 0.15f : 1f;
            leftEye.localScale = new Vector3(0.09f, 0.12f * blink, 0.06f);
            rightEye.localScale = new Vector3(0.09f, 0.12f * blink, 0.06f);

            if (state.State == PetState.Recovering)
            {
                petRoot.position = Vector3.SmoothDamp(petRoot.position, Vector3.zero, ref settleVelocity, 0.16f);
                petRoot.rotation = Quaternion.Slerp(petRoot.rotation, Quaternion.identity, Time.deltaTime * 8f);
                head.localRotation = Quaternion.Slerp(head.localRotation, Quaternion.identity, Time.deltaTime * 8f);
                if (petRoot.position.sqrMagnitude < 0.0003f && Quaternion.Angle(petRoot.rotation, Quaternion.identity) < 0.5f)
                    state.Send(PetEvent.Recovered);
            }
        }

        private void ReadPointer()
        {
            if (Input.touchCount > 0)
            {
                var touch = Input.GetTouch(0);
                if (touch.phase == TouchPhase.Began) PointerDown(touch.position);
                else if (touch.phase == TouchPhase.Moved || touch.phase == TouchPhase.Stationary) PointerMove(touch.position);
                else if (touch.phase == TouchPhase.Ended || touch.phase == TouchPhase.Canceled) PointerUp();
            }
            else if (Input.GetMouseButtonDown(0)) PointerDown(Input.mousePosition);
            else if (Input.GetMouseButton(0)) PointerMove(Input.mousePosition);
            else if (Input.GetMouseButtonUp(0)) PointerUp();
        }

        private void PointerDown(Vector2 point)
        {
            if (showSettings || !HitPet(point)) return;
            pointerStart = pointerNow = point;
            pointerStartTime = Time.time;
            pointerActive = true;
            pointerMoved = false;
            state.Send(PetEvent.Look);
        }

        private void PointerMove(Vector2 point)
        {
            if (!pointerActive) return;
            pointerNow = point;
            var delta = point - pointerStart;
            if (delta.magnitude > petThresholdPixels) pointerMoved = true;
            if (!pointerMoved && state.State != PetState.Held && Time.time - pointerStartTime > holdDelay)
            {
                state.Send(PetEvent.BeginHold);
                Feedback(1, liftSound);
            }
            if (state.State == PetState.Held)
            {
                petRoot.position = new Vector3(Mathf.Clamp(delta.x * dragWorldScale, -1.25f, 1.25f),
                    Mathf.Clamp(delta.y * dragWorldScale + 0.18f, 0, 1.25f), 0);
                petRoot.rotation = Quaternion.Euler(0, Mathf.Clamp(delta.x * 0.12f, -45, 45),
                    Mathf.Clamp(-delta.x * 0.04f, -13, 13));
            }
            else if (pointerMoved)
            {
                state.Send(PetEvent.BeginPet);
                head.localRotation = Quaternion.Euler(0, Mathf.Clamp(delta.x * 0.10f, -15, 15),
                    Mathf.Clamp(-delta.x * 0.03f, -9, 9));
                if (Time.time - lastPetHaptic > 0.24f)
                {
                    Haptic(0);
                    lastPetHaptic = Time.time;
                }
            }
        }

        private void PointerUp()
        {
            if (!pointerActive) return;
            var held = state.State == PetState.Held;
            if (!pointerMoved && !held)
            {
                head.localRotation = Quaternion.Euler(-9, 0, 0);
                Feedback(0, pokeSound);
            }
            pointerActive = false;
            state.Send(PetEvent.Release);
            if (held) Feedback(2, landSound);
        }

        private bool HitPet(Vector2 point)
        {
            var ray = sceneCamera.ScreenPointToRay(point);
            if (!Physics.Raycast(ray, out var hit, 30)) return false;
            return hit.transform == petRoot || hit.transform.IsChildOf(petRoot);
        }

        private static AudioClip Chirp(string name, float start, float end, float duration)
        {
            const int sampleRate = 22050;
            var count = Mathf.RoundToInt(sampleRate * duration);
            var samples = new float[count];
            for (var i = 0; i < count; i++)
            {
                var progress = (float)i / count;
                var frequency = Mathf.Lerp(start, end, progress);
                var envelope = Mathf.Pow(Mathf.Sin(Mathf.PI * progress), 1.7f);
                samples[i] = Mathf.Sin(2 * Mathf.PI * frequency * i / sampleRate) * envelope * 0.22f;
            }
            var clip = AudioClip.Create(name, count, 1, sampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }

        private void Feedback(int style, AudioClip clip)
        {
            Haptic(style);
            if (soundEnabled) audioSource.PlayOneShot(clip);
        }

        private void Haptic(int style)
        {
            if (!hapticsEnabled) return;
#if UNITY_IOS && !UNITY_EDITOR
            WildboundHaptic(style);
#endif
        }

        private void OnGUI()
        {
            var scale = Screen.width / 390f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1));
            var height = Screen.height / scale;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 17, fontStyle = FontStyle.Bold };
                titleStyle.normal.textColor = Color.white;
                smallStyle = new GUIStyle(GUI.skin.label) { fontSize = 10 };
                smallStyle.normal.textColor = new Color(0.68f, 0.76f, 0.68f);
                labelStyle = new GUIStyle(GUI.skin.label) { fontSize = 11, alignment = TextAnchor.MiddleCenter };
                labelStyle.normal.textColor = new Color(0.68f, 0.76f, 0.68f);
                hintStyle = new GUIStyle(GUI.skin.label) { fontSize = 25, alignment = TextAnchor.MiddleCenter };
                hintStyle.normal.textColor = Color.white;
            }
            GUI.Label(new Rect(28, 55, 260, 30), "W I L D B O U N D", titleStyle);
            GUI.Label(new Rect(28, 84, 240, 25), "LIFE LAB / UNITY 001", smallStyle);
            if (GUI.Button(new Rect(335, 53, 38, 36), "SET")) showSettings = !showSettings;
            if (showSettings)
            {
                GUI.Box(new Rect(70, 125, 250, 150), "Senses");
                var sound = GUI.Toggle(new Rect(95, 170, 200, 30), soundEnabled, "Sound");
                var haptics = GUI.Toggle(new Rect(95, 215, 200, 30), hapticsEnabled, "Haptics");
                if (sound != soundEnabled) { soundEnabled = sound; PlayerPrefs.SetInt("soundEnabled", sound ? 1 : 0); }
                if (haptics != hapticsEnabled) { hapticsEnabled = haptics; PlayerPrefs.SetInt("hapticsEnabled", haptics ? 1 : 0); }
            }
            GUI.Label(new Rect(0, height - 150, 390, 35), "Come closer.", hintStyle);
            GUI.Label(new Rect(0, height - 110, 390, 28), "Stroke to comfort  ·  Hold to lift", labelStyle);
        }
    }
}
