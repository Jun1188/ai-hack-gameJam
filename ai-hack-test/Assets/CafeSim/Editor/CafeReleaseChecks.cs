using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace CafeSim.Editor
{
    public static class CafeReleaseChecks
    {
        static void Require(bool ok, string description)
        {
            if (!ok) throw new InvalidOperationException("Cafe release check: " + description);
        }

        // Run in an isolated Unity batch process with no live API request.
        public static void TestSettings()
        {
            string pref = CafeModelPreferences.PreferenceKey;
            bool old = PlayerPrefs.HasKey(pref);
            string saved = PlayerPrefs.GetString(pref, "");
            var previous = CafeModelPreferences.Load();
            string previousKey = CafeModelPreferences.SessionKey(previous);
            string gemini = Environment.GetEnvironmentVariable("GEMINI_API_KEY");
            var editor = CafeApiRuntimeSettings.Load();
            GameObject go = null;
            try
            {
                Environment.SetEnvironmentVariable("GEMINI_API_KEY", null);
                CafeApiRuntimeSettings.Save(new CafeApiRuntimeSettings.Values());
                PlayerPrefs.DeleteKey(pref);
                Require(CafeModelPreferences.NeedsSetup(), "new install prompts for API or local choice");
                var data = new CafeModelPreferenceData();
                Require(!CafeModelPreferences.Save(data, "", out _), "missing Gemini key rejected");
                const string dummy = "offline-test-key-not-a-real-credential";
                Require(CafeModelPreferences.Save(data, dummy, out _), "enter/save key");
                Require(!CafeModelPreferences.NeedsSetup(), "registered key clears initial prompt");
                Require(!PlayerPrefs.GetString(pref).Contains(dummy), "key never persisted in PlayerPrefs");
                go = new GameObject("Cafe Settings Test");
                var model = go.AddComponent<LocalCafeModel>();
                CafeModelPreferences.Apply(model);
                Require(model.runtimeApiKey == dummy && model.backend == CafeResponseBackend.Gemini, "key reaches game model");
                CafeModelPreferences.SelectProvider(data, CafeApiProvider.OpenAI);
                data.model = "test-model";
                Require(CafeModelPreferences.SessionKey(data) == "", "provider switch isolates key");
                CafeModelPreferences.SelectProvider(data, CafeApiProvider.Compatible);
                data.model = "local"; data.endpoint = "http://127.0.0.1:1234/v1/chat/completions";
                Require(CafeModelPreferences.Save(data, "", out _), "unauthenticated loopback allowed");
                CafeModelPreferences.Apply(model);
                Require(model.apiKeyEnvironmentVariable == "" && model.runtimeApiKey == "", "loopback does not demand or reuse key");
                data.useApi = false;
                Require(CafeModelPreferences.Save(data, "", out _), "local option works without API");
                CafeModelPreferences.Apply(model);
                Require(model.backend == CafeResponseBackend.LocalModel && model.runtimeApiKey == "", "local choice applies without key");
                Require(!LocalCafeModel.ValidApiEndpoint("http://example.org/v1/chat/completions"), "remote plaintext HTTP forbidden");
                Require(!LocalCafeModel.ValidApiEndpoint("https://example.org/?key=secret"), "URL credentials forbidden");
                Debug.Log("CAFE_SETTINGS_CHECKS_PASSED (10+ assertions; no API calls)");
            }
            finally
            {
                if (go != null) UnityEngine.Object.DestroyImmediate(go);
                Environment.SetEnvironmentVariable("GEMINI_API_KEY", gemini);
                CafeApiRuntimeSettings.Save(editor);
                CafeModelPreferences.Save(previous, previousKey, out _);
                if (old) PlayerPrefs.SetString(pref, saved); else PlayerPrefs.DeleteKey(pref);
                PlayerPrefs.Save();
            }
        }

        public static void BuildWindows()
        {
            string output = Environment.GetEnvironmentVariable("CAFE_BUILD_OUTPUT");
            if (string.IsNullOrWhiteSpace(output) || !output.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Set CAFE_BUILD_OUTPUT to an absolute Cafe.exe output path.");
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(output)));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path).ToArray(),
                locationPathName = output, target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException("Windows build failed: " + report.summary.result);
            Debug.Log("CAFE_WINDOWS_BUILD_PASSED");
        }
    }
}
