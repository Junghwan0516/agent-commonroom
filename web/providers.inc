<dialog id="providerDialog" aria-labelledby="providerTitle">
<form id="providerForm" autocomplete="off">
<h2 id="providerTitle">GPT &amp; Gemini</h2>
<p id="providerHelp"></p>
<div class="rolepick">
<label>Draft · 초안<select id="draftProvider"><option value="openai">OpenAI GPT</option><option value="gemini">Google Gemini</option></select></label>
<label>Review · 검토<select id="reviewProvider"><option value="gemini">Google Gemini</option><option value="openai">OpenAI GPT</option></select></label>
</div>
<fieldset id="openaiBox"><legend>OpenAI</legend>
<label>Model ID<input id="openaiModel" value="gpt-4.1-mini" maxlength="44" required></label>
<label>OpenAI API key<input id="openaiKey" type="password" autocomplete="off" maxlength="512" required></label></fieldset>
<fieldset id="geminiBox"><legend>Google Gemini</legend>
<label>Model ID<input id="geminiModel" value="gemini-3.8-flash" maxlength="47" required></label>
<label>Gemini API key<input id="geminiKey" type="password" autocomplete="off" maxlength="512" required></label></fieldset>
<p id="charges"></p>
<div class="rolepick"><button type="button" id="cancelAPI">Cancel · 취소</button><button id="submitAPI" class="primary">Run API · API 실행</button></div>
</form></dialog>
