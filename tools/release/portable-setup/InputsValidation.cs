// SPDX-License-Identifier: MIT

using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed partial class SetupWindow
{
    private readonly Timer inputCheckTimer = new Timer { Interval = 400 };
    private int inputRevision, checkedRevision = -1;
    private bool checkingInputs, inputsReady, resumeBuild;

    private void InitializeInputCheck()
    {
        build.Enabled = false;
        foreach (var field in new[] { dump, update, eboot })
            field.TextChanged += delegate { QueueInputCheck(); };
        inputCheckTimer.Tick += async delegate { await CheckInputs(); };
        Shown += delegate { ScheduleInputCheck(); };
    }

    private void QueueInputCheck()
    {
        inputRevision++;
        inputsReady = build.Enabled = false;
        resumeBuild = false;
        RefreshBuildCaption();
        foreach (var field in new[] { dump, update, eboot }) field.BackColor = Surface;
        ScheduleInputCheck();
    }

    private void ScheduleInputCheck()
    {
        inputCheckTimer.Stop();
        if (!running && !checkingInputs && checkedRevision != inputRevision)
            inputCheckTimer.Start();
    }

    private void RefreshBuildCaption() { build.Text = T(resumeBuild ? "Resume" : "Build"); }

    private async Task CheckInputs(bool refresh = false)
    {
        inputCheckTimer.Stop();
        if (running || checkingInputs || (!refresh && checkedRevision == inputRevision)) return;
        int revision = inputRevision;
        checkingInputs = true;
        inputsReady = build.Enabled = false;
        try
        {
            string disc = Absolute(dump.Text), patch = Absolute(update.Text), elf = Absolute(eboot.Text);
            if (disc == "" || patch == "" || elf == "")
            {
                output.Clear();
                SetStatus("Select the disc copy, patch folder and EBOOT.elf.");
                return;
            }

            SetStatus("Checking the selected paths…");
            CheckOutputPath(dataDir);
            Directory.CreateDirectory(dataDir);
            CheckOutputPath(Path.Combine(root, "build"));
            var errors = new StringBuilder();
            var args = new[] { "--root", root, "--dump", disc, "--update", patch, "--eboot", elf, "--build", Path.Combine(root, "build") };
            var command = PythonCommand("firstrun_check.py", args);
            int code = await Task.Run(() => RunBuild(command, line =>
            {
                lock (errors) errors.AppendLine(line);
            }));
            if (IsDisposed || revision != inputRevision) return;
            if (code == 0 && !resumeBuild)
            {
                bool canResume = await Task.Run(() => HasResumableBuild(disc, patch, elf));
                if (IsDisposed || revision != inputRevision) return;
                resumeBuild = canResume;
            }

            inputsReady = code == 0;
            build.Enabled = inputsReady && !running;
            RefreshBuildCaption();
            if (running) return;
            if (inputsReady) SetStatus("Game files verified. Ready to build.");
            else SetStatus("Review the selected paths. The log shows the details.");
            var text = errors.ToString();
            output.Text = text;
            if (!inputsReady)
            {
                Color invalid = Color.FromArgb(65, 25, 27);
                foreach (var line in text.Split('\n'))
                {
                    if (line.StartsWith("FAIL D", StringComparison.Ordinal)) dump.BackColor = invalid;
                    if (line.StartsWith("FAIL U", StringComparison.Ordinal)) update.BackColor = invalid;
                    if (line.StartsWith("FAIL E", StringComparison.Ordinal) || line.StartsWith("FAIL H", StringComparison.Ordinal))
                        eboot.BackColor = invalid;
                }
            }
        }
        catch (Exception ex)
        {
            if (!IsDisposed && revision == inputRevision && !running)
                status.Text = T("Could not check the selected paths.") + " " + ex.Message;
        }
        finally
        {
            checkingInputs = false;
            if (!IsDisposed)
            {
                if (revision == inputRevision) checkedRevision = revision;
                else ScheduleInputCheck();
            }
        }
    }

    private bool HasResumableBuild(string disc, string patch, string elf)
    {
        string recorded = Path.Combine(root, "build", "paths.json");
        if (!File.Exists(recorded)) return false;
        try
        {
            var paths = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(recorded));
            string iso = RecordedPath(paths, "iso");
            string savedDisc = iso == "" ? RecordedPath(paths, "dump") : iso;
            if (!SamePath(savedDisc, disc) || !SamePath(RecordedPath(paths, "update"), patch) ||
                !SamePath(RecordedPath(paths, "eboot"), elf)) return false;
            var result = new StringBuilder();
            var command = PythonCommand("firstrun.py", new[] { "--root", root, "--dump", disc,
                "--update", patch, "--eboot", elf, "--dry-run" });
            int code = RunBuild(command, line => { lock (result) result.AppendLine(line); });
            return code == 0 && System.Text.RegularExpressions.Regex.IsMatch(result.ToString(), @"(?m)^\d+/\d+.*\s done\s");
        }
        catch (Exception) { return false; } // A build-state read failure does not invalidate the game files.
    }

    private static string RecordedPath(Dictionary<string, object> values, string name)
    {
        object value;
        return values != null && values.TryGetValue(name, out value) ? value as string ?? "" : "";
    }

    private bool SamePath(string saved, string chosen)
    {
        return saved != "" && string.Equals(Absolute(saved).TrimEnd(Path.DirectorySeparatorChar),
            chosen.TrimEnd(Path.DirectorySeparatorChar), StringComparison.OrdinalIgnoreCase);
    }
}
