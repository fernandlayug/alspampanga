(function ($) {
    $.fn.paginate = function (options) {
        var settings = $.extend({
            itemsPerPage: 1
        }, options);

        var container = $(this);
        var pages = container.find('.page');
        var currentPage = 1;

        // Show the initial page
        showPage(currentPage);

        // Handle next page button click
        container.on('click', '.next-page', function () {
            if (currentPage < pages.length) {
                currentPage++;
                showPage(currentPage);
            }
        });

        // Handle previous page button click
        container.on('click', '.prev-page', function () {
            if (currentPage > 1) {
                currentPage--;
                showPage(currentPage);
            }
        });

        function showPage(pageNumber) {
            pages.hide();
            container.find('#page-' + pageNumber).show();
        }
    };
})(jQuery);
