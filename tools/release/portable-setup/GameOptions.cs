// SPDX-License-Identifier: MIT

using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed partial class SetupWindow
{
    private sealed class GameOption
    {
        internal SetupButton Picker;
        internal ToolStripDropDownMenu Menu;
        internal int Selected;
        internal bool Changed;
        internal readonly string Key, Flag, Label;
        internal readonly string[] Values, Labels;

        internal GameOption(string key, string flag, string label, string[] values, string[] labels, int selected = 0)
        {
            Key = key;
            Flag = flag;
            Label = label;
            Values = values;
            Labels = labels;
            Selected = selected;
        }
    }

    private readonly GameOption[] gameChoices = {
        new GameOption("layout", "--pad-layout", "Controller layout",
            new[] { "original", "modern" }, new[] { "Original", "Modern" }),
        new GameOption("prompts", "--button-prompts", "Button prompts",
            new[] { "auto", "ps3", "ps4", "xbox", "keyboard" }, new[] { "Automatic", "PS3", "PS4 / PS5", "Xbox", "Keyboard" }),
        new GameOption("display", "--display-mode", "Display mode",
            new[] { "windowed", "borderless", "fullscreen" }, new[] { "Windowed", "Borderless window", "Fullscreen" }, 1)
    };
    private static readonly Color SelectionInk = Color.FromArgb(255, 203, 127);
    private TableLayoutPanel gameOptions;
    private bool gameOptionsLoaded;

    private Control MakeGameOptions()
    {
        gameOptions = new TableLayoutPanel { AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink,
            ColumnCount = 1, RowCount = 1, Dock = DockStyle.Top, Padding = new Padding(0, 8, 0, 12), Margin = Padding.Empty };
        gameOptions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        var fields = new TableLayoutPanel { AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink,
            ColumnCount = gameChoices.Length, RowCount = 2, Anchor = AnchorStyles.Left, Margin = Padding.Empty };
        fields.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        fields.RowStyles.Add(new RowStyle(SizeType.Absolute, 42));
        foreach (var choice in gameChoices)
        {
            int column = fields.ColumnStyles.Count;
            fields.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 218));
            var label = new Label { AutoSize = true, Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft,
                ForeColor = SelectionInk, BackColor = Background, Margin = new Padding(5, 0, 5, 5) };
            Translate(label, choice.Label);
            choice.Menu = new ToolStripDropDownMenu { ShowImageMargin = false, ShowCheckMargin = false,
                BackColor = Surface, ForeColor = SelectionInk, Renderer = new SelectionRenderer() };
            choice.Picker = Button("", () =>
            {
                choice.Menu.MinimumSize = new Size(choice.Picker.Width, 0);
                choice.Menu.Show(choice.Picker, new Point(0, choice.Picker.Height));
            });
            choice.Picker.AccessibleRole = AccessibleRole.ButtonDropDown;
            choice.Picker.SelectionArrow = true;
            choice.Picker.ForeColor = SelectionInk;
            choice.Picker.Dock = DockStyle.Fill;
            choice.Picker.AutoSize = false;
            choice.Picker.Padding = new Padding(9, 5, 9, 5);
            choice.Picker.Margin = new Padding(5, 0, 5, 0);
            choice.Picker.Disposed += delegate { choice.Menu.Dispose(); };
            fields.Controls.Add(label, column, 0);
            fields.Controls.Add(choice.Picker, column, 1);
        }
        gameOptions.Controls.Add(fields, 0, 0);
        return gameOptions;
    }

    private void SetGameOptionsEnabled(bool enabled)
    {
        // Keep labels readable while the build locks the selectors.
        foreach (var choice in gameChoices) choice.Picker.Enabled = enabled;
    }

    private void UpdateGameChoiceCaption(GameOption choice)
    {
        choice.Picker.Text = T(choice.Labels[choice.Selected]);
        choice.Picker.AccessibleName = T(choice.Label) + ": " + T(choice.Labels[choice.Selected]);
        for (int i = 0; i < choice.Menu.Items.Count; i++)
            ((ToolStripMenuItem)choice.Menu.Items[i]).Checked = i == choice.Selected;
    }

    private sealed class SelectionRenderer : ToolStripProfessionalRenderer
    {
        internal SelectionRenderer() : base(new MenuColors()) { }

        protected override void OnRenderMenuItemBackground(ToolStripItemRenderEventArgs e)
        {
            var item = (ToolStripMenuItem)e.Item;
            if (!item.Checked && !item.Selected) { base.OnRenderMenuItemBackground(e); return; }
            using (var fill = new SolidBrush(Primary))
                e.Graphics.FillRectangle(fill, new Rectangle(Point.Empty, item.Size));
        }
    }

    private void TranslateGameOptions()
    {
        foreach (var choice in gameChoices)
        {
            foreach (ToolStripItem item in choice.Menu.Items.Cast<ToolStripItem>().ToArray()) item.Dispose();
            for (int i = 0; i < choice.Labels.Length; i++)
            {
                int index = i;
                var item = new ToolStripMenuItem(T(choice.Labels[i])) { ForeColor = SelectionInk,
                    TextAlign = ContentAlignment.MiddleCenter, Padding = new Padding(10, 7, 10, 7) };
                item.Click += delegate
                {
                    choice.Selected = index;
                    choice.Changed = true;
                    UpdateGameChoiceCaption(choice);
                };
                choice.Menu.Items.Add(item);
            }
            UpdateGameChoiceCaption(choice);
        }
    }

    private async Task ReadGameOptions()
    {
        try { await LoadGameOptions(); }
        catch (Exception ex) { if (!IsDisposed) AppendOutput(T("Could not read game selections.") + " " + ex.Message); }
    }

    partial void AddBuildOptions(List<string> args)
    {
        foreach (var choice in gameChoices)
            if (gameOptionsLoaded || choice.Changed) args.AddRange(new[] { choice.Flag, choice.Values[choice.Selected] });
    }

    private async Task LoadGameOptions()
    {
        var command = PythonCommand("firstrun.py", new[] { "--root", root, "--setup-options" });
        var output = new StringBuilder();
        int code = await Task.Run(() => RunBuild(command, line => { lock (output) output.AppendLine(line); }));
        if (IsDisposed) return;
        if (code != 0) throw new IOException(output.ToString().Trim());
        var current = json.Deserialize<Dictionary<string, string>>(output.ToString());
        foreach (var choice in gameChoices)
        {
            string value;
            if (choice.Changed || !current.TryGetValue(choice.Key, out value)) continue;
            int index = Array.IndexOf(choice.Values, value);
            if (index >= 0) choice.Selected = index;
            UpdateGameChoiceCaption(choice);
        }
        gameOptionsLoaded = true;
    }
}
