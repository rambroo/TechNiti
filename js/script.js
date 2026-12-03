(function ($) {
  "use strict";

  var donationAmount = 0;

  $(".educationBlock").css("display", "block");
  $(".foodBlock").css("display", "none");
  $(".materialBlock").css("display", "none");

  $(".donation_text").text("Adopt a child Financially");
  $(".donate-material label").text(
    "I Would Like To Donate Clothing / Study Materials / Technology to study"
  );
  $("#donateCategory").val("Education");
  $("#donateAmount").val(0);
  $("#moneyMaterial").val("Money");
  $("#paymentMode").val("Online");

  $("#donation-one").click(function () {
    $("#other-payment").val("");
    $(".education_club").fadeIn();
    $(".other_club").hide();

    $(".accept-autodebit").fadeIn();

    $(".educationBlock").fadeIn();
    $(".foodBlock").hide();
    $(".materialBlock").hide();
    $(".donation_text").text("Adopt a child Financially");
    $(".donate-material label").text(
      "I Would Like To Donate Clothing / Study Materials / Technology to study"
    );
    $("#donateCategory").val("Education");
    $("#donate-form").attr("action", "donate-subscribe-db.php");
  });

  $("#donation-two").click(function () {
    $("#other-payment").val("");
    $(".other_club").fadeIn();
    $(".education_club").hide();

    $(".accept-autodebit").hide();

    $(".educationBlock").hide();
    $(".foodBlock").fadeIn();
    $(".materialBlock").hide();
    $(".donation_text").text("Any amount");
    $(".donate-material label").text(
      "I Would Like To Donate Cooked Food / Packaged Food"
    );
    $("#donateCategory").val("Food");
    $("#donate-form").attr("action", "donate-payment-db.php");
  });

  $("#donation-three").click(function () {
    $("#other-payment").val("");
    $(".other_club").fadeIn();
    $(".education_club").hide();

    $(".accept-autodebit").hide();

    $(".educationBlock").hide();
    $(".foodBlock").hide();
    $(".materialBlock").fadeIn();
    $(".donation_text").text("Study Supplies, Art supplies, Games and Toys");
    $(".donate-material label").text(
      "I Would Like To Donate Books / Stationery / Art Materials"
    );
    $("#donateCategory").val("Materials");
    $("#donate-form").attr("action", "donate-payment-db.php");
  });

  $("#amount-one").click(function () {
    $("#other-payment").val("");
    donationAmount = 300;
    $(".donation-total strong").text("Rs.300");
    $("#donateAmount").val(300);
  });
  $("#amount-two").click(function () {
    $("#other-payment").val("");
    donationAmount = 500;
    $(".donation-total strong").text("Rs.500");
    $("#donateAmount").val(500);
  });
  $("#amount-three").click(function () {
    $("#other-payment").val("");
    donationAmount = 1000;
    $(".donation-total strong").text("Rs.1000");
    $("#donateAmount").val(1000);
  });
  $("#amount-four").click(function () {
    $("#other-payment").val("");
    donationAmount = 2000;
    $(".donation-total strong").text("Rs.2000");
    $("#donateAmount").val(2000);
  });
  $("#amount-five").click(function () {
    $("#other-payment").val("");
    donationAmount = 3000;
    $(".donation-total strong").text("Rs.3000");
    $("#donateAmount").val(3000);
  });
  $("#amount-six").click(function () {
    $("#other-payment").val("");
    donationAmount = 4500;
    $(".donation-total strong").text("Rs.4500");
    $("#donateAmount").val(4500);
  });
  $("#amount-seven").click(function () {
    $("#other-payment").val("");
    donationAmount = 1500;
    $(".donation-total strong").text("Rs.1500");
    $("#donateAmount").val(1500);
  });
  $("#amount-eight").click(function () {
    $("#other-payment").val("");
    donationAmount = 3000;
    $(".donation-total strong").text("Rs.3000");
    $("#donateAmount").val(3000);
  });
  $("#amount-nine").click(function () {
    $("#other-payment").val("");
    donationAmount = 4500;
    $(".donation-total strong").text("Rs.4500");
    $("#donateAmount").val(4500);
  });

  $("#other-payment").on("change paste keyup", function () {
    $("#amount-one").prop("checked", false);
    $("#amount-two").prop("checked", false);
    $("#amount-three").prop("checked", false);

    $(".donation-total strong").text("Rs." + $(this).val());
    $("#donateAmount").val($(this).val());
    donationAmount = $(this).val();
  });

  $("#donation-one").click(function () {
    $("#donate-form").attr("action", "donate-subscribe-db.php");
  });

  $("#donate-material").change(function () {
    if (this.checked) {
      //alert("donate-db.php");
      $("#donate-form").attr("action", "donate-db.php");
    } else {
      //alert("donate-payment-db.php");
      $("#donate-form").attr("action", "donate-payment-db.php");
    }
  });

  $(".donate-material").click(function () {
    if ($("#donate-material").prop("checked") == true) {
      $(".money-box").hide();
      $(".payment-box").hide();
      $(".donation-total-box").hide();

      $("#amount-one").prop("checked", false);
      $("#amount-two").prop("checked", false);
      $("#amount-three").prop("checked", false);

      $("#donateAmount").val(0);
      $("#moneyMaterial").val("Materials");
    } else {
      $(".money-box").show();
      $(".payment-box").show();
      $(".donation-total-box").show();

      $("#donateAmount").val(0);
      $("#moneyMaterial").val("Money");
    }
  });

  $(".paymentBox .radio-block").click(function () {
    if ($("#payment-1").prop("checked") == true) {
      $("#paymentMode").val("Online");
    }
    if ($("#payment-2").prop("checked") == true) {
      $("#paymentMode").val("Paytm");
    }
    if ($("#payment-3").prop("checked") == true) {
      $("#paymentMode").val("GPay");
    }
  });

  // function getSundayCountBetweenDates(startDate, endDate) {
  //   var totalSundays = 0;
  //   for (var i = startDate; i <= endDate; i.setDate(i.getDate() + 1)) {
  //     if (i.getDay() == 0) totalSundays++;
  //   }
  //   return totalSundays;
  // }

  var startDate = new Date("2025-01-18");
  var mealsStartDate = new Date("2026-07-31"); // ~14 lakh meals per July 2026 newsletter (Ganeshotsav banner, page 21)
  var endDate = new Date();
  var timeDiff = endDate - startDate;
  const daysPassed = Math.floor(timeDiff / (1000 * 60 * 60 * 24));
  console.log(daysPassed);
  var mealDays = Math.max(0, Math.floor((endDate - mealsStartDate) / (1000 * 60 * 60 * 24)));
  var peopleServed = mealDays * 375 + 1400000;
  var hoursCompleted = "160000";
  hoursCompleted = getTotalHours(hoursCompleted, 60, startDate);

  var peopleServed = Math.round(peopleServed);
  $(".total_sundays").attr("data-stop", peopleServed);
  $(".total_hours").attr("data-stop", hoursCompleted);
  $(".people_served").attr("data-stop", peopleServed);

  //Hide Loading Box (Preloader)
  function handlePreloader() {
    if ($(".preloader").length) {
      $("body").addClass("page-loaded");
      $(".preloader").delay(1500).fadeOut(0);
    }
  }

  function getTotalHours(initialValue, increment, startDate) {
    const today = new Date();
    const timeDiff = today - startDate; // Difference in milliseconds

    const daysPassed = Math.floor(timeDiff / (1000 * 60 * 60 * 24));
    return Number(initialValue) + Number(daysPassed) * Number(increment);
  }

  //Update Header Style and Scroll to Top
  function headerStyle() {
    if ($(".main-header").length) {
      var windowpos = $(window).scrollTop();
      var siteHeader = $(".main-header");
      var scrollLink = $(".scroll-to-top");
      var sticky_header = $(".main-header .sticky-header");
      if (windowpos > 100) {
        siteHeader.addClass("fixed-header");
        sticky_header.addClass("animated slideInDown");
        scrollLink.fadeIn(300);
      } else {
        siteHeader.removeClass("fixed-header");
        sticky_header.removeClass("animated slideInDown");
        scrollLink.fadeOut(300);
      }
    }
  }

  headerStyle();

  //Submenu Dropdown Toggle
  if ($(".main-header li.dropdown ul").length) {
    $(".main-header .navigation li.dropdown").append(
      '<div class="dropdown-btn"><span class="fa fa-angle-right"></span></div>'
    );
  }

  //Mobile Nav Hide Show
  if ($(".mobile-menu").length) {
    $(".mobile-menu .menu-box").mCustomScrollbar();

    var mobileMenuContent = $(".main-header .nav-outer .main-menu").html();
    $(".mobile-menu .menu-box .menu-outer").append(mobileMenuContent);
    //$('.sticky-header .main-menu').append(mobileMenuContent);

    //Dropdown Button
    $(".mobile-menu li.dropdown .dropdown-btn").on("click", function () {
      $(this).toggleClass("open");
      $(this).prev("ul").slideToggle(500);
    });
    //Menu Toggle Btn
    $(".mobile-nav-toggler").on("click", function () {
      $("body").addClass("mobile-menu-visible");
    });

    //Menu Toggle Btn
    $(".mobile-menu .menu-backdrop,.mobile-menu .close-btn").on(
      "click",
      function () {
        $("body").removeClass("mobile-menu-visible");
      }
    );
  }

  //Search Popup
  if ($("#search-popup").length) {
    //Show Popup
    $(".search-toggler").on("click", function () {
      $("#search-popup").addClass("popup-visible");
    });
    $(document).keydown(function (e) {
      if (e.keyCode === 27) {
        $("#search-popup").removeClass("popup-visible");
      }
    });
    //Hide Popup
    $(".close-search,.search-popup .overlay-layer").on("click", function () {
      $("#search-popup").removeClass("popup-visible");
    });
  }

  // Lazyload Images
  if ($(".lazy-image").length) {
    new LazyLoad({
      elements_selector: ".lazy-image",
      load_delay: 0,
      threshold: 300,
    });
  }

  /////////////////////////////
  //Universal Code for All Owl Carousel Sliders
  /////////////////////////////

  if ($(".love-carousel").length) {
    $(".love-carousel").each(function (index) {
      var $owlAttr = {},
        $extraAttr = $(this).data("options");
      $.extend($owlAttr, $extraAttr);
      $(this).owlCarousel($owlAttr);
    });
  }

  // Donation Progress Bar
  if ($(".count-bar").length) {
    $(".count-bar").appear(
      function () {
        var el = $(this);
        var percent = el.data("percent");
        $(el).css("width", percent).addClass("counted");
      },
      { accY: -50 }
    );
  }

  //Fact Counter + Text Count
  if ($(".count-box").length) {
    $(".count-box").appear(
      function () {
        var $t = $(this),
          n = $t.find(".count-text").attr("data-stop"),
          r = parseInt($t.find(".count-text").attr("data-speed"), 10);

        if (!$t.hasClass("counted")) {
          $t.addClass("counted");
          $({
            countNum: $t.find(".count-text").text(),
          }).animate(
            {
              countNum: n,
            },
            {
              duration: r,
              easing: "linear",
              step: function () {
                $t.find(".count-text").text(Math.floor(this.countNum));
              },
              complete: function () {
                $t.find(".count-text").text(this.countNum);
              },
            }
          );
        }
      },
      { accY: 0 }
    );
  }

  //MixitUp Gallery Filters
  if ($(".filter-list").length) {
    $(".filter-list").mixItUp({});
  }

  //Tabs Box
  if ($(".tabs-box").length) {
    $(".tabs-box .tab-buttons .tab-btn").on("click", function (e) {
      e.preventDefault();
      var target = $($(this).attr("data-tab"));

      if ($(target).is(":visible")) {
        return false;
      } else {
        target
          .parents(".tabs-box")
          .find(".tab-buttons")
          .find(".tab-btn")
          .removeClass("active-btn");
        $(this).addClass("active-btn");
        target
          .parents(".tabs-box")
          .find(".tabs-content")
          .find(".tab")
          .fadeOut(0);
        target
          .parents(".tabs-box")
          .find(".tabs-content")
          .find(".tab")
          .removeClass("active-tab");
        $(target).fadeIn(300);
        $(target).addClass("active-tab");
      }
    });
  }

  //Accordion Box
  if ($(".accordion-box").length) {
    $(".accordion-box").on("click", ".acc-btn", function () {
      var outerBox = $(this).parents(".accordion-box");
      var target = $(this).parents(".accordion");

      if ($(this).hasClass("active") !== true) {
        $(outerBox).find(".accordion .acc-btn").removeClass("active");
      }

      if ($(this).next(".acc-content").is(":visible")) {
        return false;
      } else {
        $(this).addClass("active");
        $(outerBox).children(".accordion").removeClass("active-block");
        $(outerBox).find(".accordion").children(".acc-content").slideUp(300);
        target.addClass("active-block");
        $(this).next(".acc-content").slideDown(300);
      }
    });
  }

  //Price Range Slider
  if ($(".price-range-slider").length) {
    $(".price-range-slider").slider({
      range: true,
      min: 0,
      max: 400,
      values: [50, 300],
      slide: function (event, ui) {
        $("input.property-amount").val(ui.values[0] + " - " + ui.values[1]);
      },
    });

    $("input.property-amount").val(
      $(".price-range-slider").slider("values", 0) +
        " - $" +
        $(".price-range-slider").slider("values", 1)
    );
  }

  //Custom Seclect Box
  if ($(".custom-select-box").length) {
    $(".custom-select-box")
      .selectmenu()
      .selectmenu("menuWidget")
      .addClass("overflow");
  }

  //Jquery Spinner / Quantity Spinner
  if ($(".quantity-spinner").length) {
    $("input.quantity-spinner").TouchSpin({
      verticalbuttons: true,
    });
  }

  //LightBox / Fancybox
  if ($(".lightbox-image").length) {
    $(".lightbox-image").fancybox({
      openEffect: "fade",
      closeEffect: "fade",
      helpers: {
        media: {},
      },
    });
  }

  //Contact Form Validation
  if ($("#contact-form").length) {
    $("#contact-form").validate({
      rules: {
        username: {
          required: true,
        },
        email: {
          required: true,
          email: true,
        },
        message: {
          required: true,
        },
      },
    });
  }

  // Scroll to a Specific Div
  if ($(".scroll-to-target").length) {
    $(".scroll-to-target").on("click", function () {
      var target = $(this).attr("data-target");
      // animate
      $("html, body").animate(
        {
          scrollTop: $(target).offset().top,
        },
        1500
      );
    });
  }

  // Elements Animation
  if ($(".wow").length) {
    var wow = new WOW({
      boxClass: "wow", // animated element css class (default is wow)
      animateClass: "animated", // animation css class (default is animated)
      offset: 0, // distance to the element when triggering the animation (default is 0)
      mobile: false, // trigger animations on mobile devices (default is true)
      live: true, // act on asynchronously loaded content (default is true)
    });
    wow.init();
  }

  /* ==========================================================================
   When document is Scrollig, do
   ========================================================================== */

  $(window).on("scroll", function () {
    headerStyle();
  });

  /* ==========================================================================
   When document is loading, do
   ========================================================================== */

  $(window).on("load", function () {
    handlePreloader();
  });
})(window.jQuery);
