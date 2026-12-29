using System;

namespace CafeSim
{
    // Editor-only override. No credential is read from Resources or written to a build.
    public static class CafeApiRuntimeSettings
    {
        public const string AssetPath = "Assets/CafeSim/Resources/CafeApiRuntimeSettings.json";
        [Serializable] public sealed class Values { public bool directInput; public string apiKey = ""; }

        public static Values Load()
        {
#if UNITY_EDITOR
            return new Values {
                directInput = UnityEditor.SessionState.GetBool(LocalCafeModel.InspectorKeyEnabled, false),
                apiKey = UnityEditor.SessionState.GetString(LocalCafeModel.InspectorKeyValue, "")
            };
#else
            return new Values();
#endif
        }

#if UNITY_EDITOR
        public static void Save(Values values)
        {
            UnityEditor.SessionState.SetBool(LocalCafeModel.InspectorKeyEnabled, values.directInput);
            UnityEditor.SessionState.SetString(LocalCafeModel.InspectorKeyValue, values.directInput ? values.apiKey?.Trim() ?? "" : "");
        }
#endif
    }
}
