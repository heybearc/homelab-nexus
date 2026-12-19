# frozen_string_literal: true

brand_root = ENV.fetch("CLOUDIGAN_BRAND_ROOT", "/app/public/cloudigan")
asset_base = ENV.fetch("CLOUDIGAN_BRAND_URL", "https://chat.cloudigan.net/cloudigan")

scripts_path = File.join(brand_root, "dashboard-scripts.html")
dashboard_scripts = File.exist?(scripts_path) ? File.read(scripts_path) : ""

configs = {
  "INSTALLATION_NAME" => "Cloudigan",
  "BRAND_NAME" => "Cloudigan",
  "BRAND_URL" => "https://www.cloudigan.com",
  "WIDGET_BRAND_URL" => "https://www.cloudigan.com",
  "LOGO" => "#{asset_base}/logo.png",
  "LOGO_DARK" => "#{asset_base}/logo.png",
  "LOGO_THUMBNAIL" => "#{asset_base}/logo-thumbnail.png",
  "TERMS_URL" => "https://www.cloudigan.com/service-agreement",
  "PRIVACY_URL" => "https://www.cloudigan.com/privacy-policy",
  "DISPLAY_MANIFEST" => true,
  "DASHBOARD_SCRIPTS" => dashboard_scripts
}

configs.each do |name, value|
  config = InstallationConfig.find_or_initialize_by(name: name)
  config.value = value
  config.locked = false if config.respond_to?(:locked=)
  config.save!
end

GlobalConfig.clear_cache

widget = Channel::WebWidget.find_by(website_url: "https://www.cloudigan.com") || Channel::WebWidget.first
if widget
  widget.update!(
    widget_color: "#103e63",
    welcome_title: "Cloudigan IT",
    welcome_tagline: "Leave a message and we will reply."
  )
end

puts({
  installation_name: GlobalConfig.get_value("INSTALLATION_NAME"),
  logo: GlobalConfig.get_value("LOGO"),
  widget_color: widget&.widget_color
}.to_json)
